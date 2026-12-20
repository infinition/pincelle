"""SO-101 kinematics and world adapted from FluidHorizon (MIT, infinition)."""

from pathlib import Path
import mujoco as mj
import numpy as np
from scipy.optimize import least_squares
from functools import lru_cache

MODEL = Path(__file__).resolve().parent / "model"
AXIS = 0.0388353


@lru_cache(maxsize=3)
def world(size=18):
    return mj.MjModel.from_xml_string(f"""
<mujoco><include file="{MODEL}/so101_new_calib.xml"/>
<compiler meshdir="{MODEL}/assets" angle="radian"/>
<option timestep=".002" integrator="implicitfast" cone="elliptic" impratio="50"/>
<worldbody>
<geom name="table" type="plane" size="1 1 .01"/>
<body name="ball"><freejoint/><geom name="sphere" type="sphere" size="{size / 1000}" mass=".035" priority="1" friction="1 .005 .0001" solref=".004 1" condim="6"/></body>
</worldbody></mujoco>""")


@lru_cache(maxsize=1024)
def ik(radius, height):
    model = world()
    d = mj.MjData(model)

    def residual(q):
        d.qpos[:6] = [0, *q, np.pi / 2 - sum(q), -0.0487, 0.5]
        mj.mj_forward(model, d)
        return d.site("gripperframe").xpos[[0, 2]] - [radius, height]

    solution = least_squares(residual, [-0.1, 0.5], gtol=1e-10)
    residual(solution.x)
    return d.qpos[:6].copy()


SIZES = [15, 18, 22]
HOME = ik(0.185, 0.078)
HOME[0] = -0.5
HOME[-1] = 0.65


def pose(d):
    # MuJoCo uses z up and wxyz. Keep that coordinate system on the wire.
    return np.column_stack((d.xpos[1:], d.xquat[1:])).round(7).ravel().tolist()


def start(size, r, p):
    m = world(size)
    d = mj.MjData(m)
    d.qpos[6:9] = [AXIS + (r - AXIS) * np.cos(p), -(r - AXIS) * np.sin(p), size / 1000]
    d.qpos[:6] = d.ctrl[:] = HOME
    mj.mj_forward(m, d)
    return m, d


def sense(d, dx, dy):
    # Simulated overhead centroid in mm, not a pixel-based detector.
    return 1000 * d.qpos[6:8] + [dx, dy]


def motor(estimate):
    x, y = estimate / 1000
    return np.clip(AXIS + np.hypot(x - AXIS, y) - 0.021, 0.16, 0.237), np.arctan2(
        -y, x - AXIS
    )


def wrist_error(d):
    # A separate, unbiased close-range sensor measures object relative to
    # the nominal centre between the jaws, before touching the sphere.
    pan = d.qpos[0]
    centre = d.site("gripperframe").xpos[:2] + 0.021 * np.array(
        [np.cos(pan), -np.sin(pan)]
    )
    return (d.qpos[6:8] - centre) * 1000


def update(weights, eta, size, error, success):
    # Two bias neurons and one linear output on one-hot diameter features.
    # Visual delta rule and tactile closure reflex operate at different scales.
    out = np.array(weights, dtype=float)
    out[:2] = np.clip(out[:2] + eta * error, -40, 40)
    if np.linalg.norm(error) < 5 and not success:
        i = SIZES.index(size) + 2
        out[i] = min(0.30, out[i] + eta * 0.14)
    return out.round(5).tolist()


def run(size, r, p, dx, dy, weights, eta):
    m, d = start(size, r, p)
    rad, pan = motor(sense(d, dx, dy) + weights[:2])
    jaw = 0.38 - weights[2 + SIZES.index(size)]
    frames = [pose(d)]
    prev = HOME
    # All times in samples of 30 ms. The controller does not attach the ball.
    path = [
        ("aim", 22, rad, 0.068, pan, 0.65),
        ("lower", 24, rad, 0.012, pan, 0.65),
        ("grasp", 16, rad, 0.012, pan, jaw),
        ("lift", 23, rad, 0.077, pan, jaw),
        ("hold", 12, rad, 0.077, pan, jaw),
        ("lower", 20, rad, 0.012, pan, jaw),
        ("release", 11, rad, 0.012, pan, 0.65),
        ("return", 21, rad, 0.068, pan, 0.65),
        ("return", 24, 0.185, 0.078, HOME[0], 0.65),
    ]
    phases = []
    held = []
    for phase, steps, radius, h, a, j in path:
        target = ik(radius, h).copy()
        target[0] = a
        target[-1] = j
        for t in range(1, steps + 1):
            d.ctrl[:] = prev + (target - prev) * (0.5 - 0.5 * np.cos(np.pi * t / steps))
            mj.mj_step(m, d, nstep=15)
            mj.mj_forward(m, d)
            frames.append(pose(d))
            if phase == "hold":
                grip = any(
                    m.nbody - 1 in c and any(b in (6, 7) for b in c)
                    for c in m.geom_bodyid[d.contact.geom]
                )
                held.append(grip and d.qpos[8] - size / 1000 > 0.04)
        if phase == "aim":
            error = wrist_error(d)
        phases.append([phase, len(frames) - 1])
        prev = target
    success = all(held)
    return dict(
        frames=frames,
        phases=phases,
        success=success,
        delta=error.round(3).tolist(),
        error=round(float(np.linalg.norm(error)), 3),
        jaw=round(jaw, 5),
        next=update(weights, eta, size, error, success),
    )


def trial(settings):
    a = settings
    vals = [a[k] for k in ["size", "r", "p", "dx", "dy", "eta"]] + a["weights"]
    bounds = (
        [(15, 22), (0.19, 0.235), (-0.8, 0.8), (-30, 30), (-30, 30), (0, 1)]
        + [(-40, 40)] * 2
        + [(0, 0.3)] * 3
    )
    if (
        a["size"] not in SIZES
        or len(vals) != len(bounds)
        or not all(
            type(v) in (float, int) and lo <= v <= hi
            for v, (lo, hi) in zip(vals, bounds)
        )
    ):
        raise ValueError
    args = vals[:5]
    fixed = run(*args, [0] * 5, 0)
    active = run(*args, a["weights"], a["eta"])
    return dict(active=active, fixed=fixed)


def geometry():
    m, d = start(18, 0.218, 0.2)
    meshes = []
    data = b""
    for i in range(m.nmesh):
        v = m.mesh_vert[m.mesh_vertadr[i] : m.mesh_vertadr[i] + m.mesh_vertnum[i]]
        f = m.mesh_face[m.mesh_faceadr[i] : m.mesh_faceadr[i] + m.mesh_facenum[i]]
        meshes.append([len(data), v.size, f.size])
        data += v.astype("<f4").tobytes() + f.astype("<u4").tobytes()
    parts = []
    for i in np.where(m.geom_group == 2)[0]:
        g = m.geom(int(i))
        mid = int(m.geom_dataid[i])
        parts.append(
            [
                int(m.geom_bodyid[i]) - 1,
                mid,
                g.pos.tolist(),
                g.quat.tolist(),
                m.mesh(mid).name.startswith("sts"),
            ]
        )
    return dict(meshes=meshes, parts=parts, home=pose(d)), data
