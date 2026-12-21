"""SO-101 kinematics and world adapted from FluidHorizon (MIT, infinition)."""

import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import mujoco as mj
import numpy as np
from scipy.optimize import least_squares

from circuit import Reflex, Sparse
from composition import Gates

MODEL = Path(__file__).resolve().parent / "model"
AXIS = 0.0388353


@lru_cache(maxsize=3)
def world(size=18):
    return mj.MjModel.from_xml_string(f"""
<mujoco><include file="{MODEL}/so101_new_calib.xml"/>
<compiler meshdir="{MODEL}/assets" angle="radian"/>
<option timestep=".002" integrator="implicitfast" cone="elliptic" impratio="50"/>
<worldbody>
<camera name="overhead" pos=".18 0 .7" projection="orthographic" fovy=".4"/>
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
HOME_RAD = 0.185
HOME = ik(HOME_RAD, 0.078)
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


def contacts(m, d):
    sphere = m.geom("sphere").id
    touching = set()
    for c in d.contact:
        if sphere in c.geom:
            touching.update(m.geom_bodyid[c.geom])
    return int(m.body("gripper").id in touching) + int(
        m.body("moving_jaw_so101_v1").id in touching
    )


def xy(radius, pan):
    return np.array(
        [AXIS + (radius - AXIS) * np.cos(pan), -(radius - AXIS) * np.sin(pan)]
    )


def aligned(d, rad, pan):
    return (
        abs(d.qpos[0] - pan) < 0.012
        and abs(np.hypot(*(d.site("gripperframe").xpos[:2] - [AXIS, 0])) + AXIS - rad)
        < 0.002
    )


def run(
    size,
    r,
    p,
    dx=0,
    dy=0,
    weights=(0, 0),
    eta=0,
    cut="none",
    color="red",
    *,
    code=None,
    record=True,
    observation=None,
    destination=None,
    wiring=(0, 0),
    playback=None,
):
    m, d = start(size, r, p)
    frames = [pose(d)] if record else []
    sensors = []
    phases = []
    signals = []
    # Static colour opponent channel, ideal segmented observation.
    rgb = {"red": (1, 0.06, 0.02), "blue": (0.02, 0.3, 1)}[color]
    brain = Reflex(cut) if code is None else Sparse(code, cut)
    if observation is None:
        estimate = sense(d, dx, dy)
    else:
        estimate, rgb = observation
        estimate = np.asarray(estimate) + [dx, dy]
    rad, pan = motor(estimate + weights)
    x, h, a, j = HOME_RAD, 0.078, HOME[0], 0.65
    held = 0
    error = None
    placing = destination is not None
    if placing:
        goal_xy = xy(*destination)
        target = motor(1000 * goal_xy)
        gates = Gates(wiring)
    inputs, outputs = [], []
    raised = False
    peak = 0.0
    settled = 0
    last_touch_distance = None
    for tick in range(1, 181 if placing else 121):
        # Threshold units with recurrent excitation. No clock input, keyframes
        # or trajectory lookup. Their transient state dies with this episode.
        matched = aligned(d, rad, pan)
        low = d.site("gripperframe").xpos[2] < 0.020
        touch = contacts(m, d)
        orient, lower, close, lift = brain.step(rgb, matched, low, touch)
        sensors.append(
            [
                int(rgb[0] - 0.5 * (rgb[1] + rgb[2]) > 0.4),
                int(matched),
                int(low),
                int(touch == 2),
            ]
        )
        if lower and error is None:
            error = wrist_error(d)
        aim = (rad, pan)
        if placing:
            inputs.append(
                [
                    *sensors[-1],
                    int(d.site("gripperframe").xpos[2] > 0.066),
                    int(aligned(d, *target)),
                ]
            )
            actions = gates.step(inputs[-1]) if playback is None else playback[tick - 1]
            redirect, release = actions
            outputs.append(actions)
            if redirect:
                aim = target
            if release:
                close = False
        # Position servo, with rate limits for the arm and jaw.
        if orient:
            x += np.clip(aim[0] - x, -0.003, 0.003)
            a += np.clip(aim[1] - a, -0.043, 0.043)
        goal = 0.078 if lift or not lower else 0.012
        h += np.clip(goal - h, -0.0035, 0.0035)
        if close:
            j = max(0.12, j - 0.028)
        else:
            j = min(0.65, j + 0.028)
        q = ik(round(float(x), 6), round(float(h), 6)).copy()
        q[0] = a
        q[-1] = j
        d.ctrl[:] = q
        mj.mj_step(m, d, nstep=15)
        mj.mj_forward(m, d)
        if record:
            frames.append(pose(d))
        contact = contacts(m, d)
        ok = contact > 0 and d.qpos[8] - size / 1000 > 0.04
        held = held + 1 if ok else 0
        if placing:
            peak = max(peak, 1000 * d.qpos[8] - size)
            raised |= bool(ok)
            if contact:
                last_touch_distance = float(
                    np.linalg.norm(d.qpos[6:8] - goal_xy) * 1000
                )
            stable = (
                np.linalg.norm(d.qpos[6:8] - goal_xy) < 0.035
                and d.qpos[8] < size / 1000 + 0.001
                and contact == 0
                and np.linalg.norm(d.qvel[6:9]) < 0.04
            )
            settled = settled + 1 if stable else 0
        signals.append([int(orient), int(lower), int(close), contact, int(lift)])
        phase = (
            "hold"
            if ok
            else "lift"
            if lift
            else "grasp"
            if close
            else "lower"
            if lower
            else "aim"
            if orient
            else "idle"
        )
        if placing:
            if release:
                phase = "drop"
            elif redirect and orient:
                phase = "transport"
            elif raised and not contact:
                phase = "rested" if settled >= 12 else "returning"
        if phases and phases[-1][0] == phase:
            phases[-1][1] += 1
        else:
            phases.append([phase, tick])
    if error is None:
        error = wrist_error(d)
    updated = np.clip(weights + eta * error, -40, 40) if orient else np.asarray(weights)
    return {
        "frames": frames,
        "phases": phases,
        "signals": signals,
        "sensors": sensors,
        "engaged": any(any(s[i] for i in [0, 1, 2, 4]) for s in signals),
        "lift": round(float(1000 * d.qpos[8] - size), 3),
        "success": raised and settled >= 12 if placing else held >= 12,
        "inputs": inputs,
        "gates": outputs,
        "peak": float(peak),
        "lastTouch": last_touch_distance,
        "raised": raised,
        "distance": float(np.linalg.norm(d.qpos[6:8] - goal_xy) * 1000)
        if placing
        else None,
        "delta": error.round(3).tolist(),
        "error": round(float(np.linalg.norm(error)), 3),
        "next": updated.round(5).tolist(),
    }


@lru_cache(maxsize=1)
def selected():
    return json.loads((MODEL.parent / "docs/discovery.json").read_text())["code"]


@lru_cache(maxsize=32)
def capture(size, r, p, color, normalized):
    # GLFW on macOS must run on the main thread. Isolate it from HTTP threads.
    completed = subprocess.run(
        [sys.executable, str(MODEL.parent / "camera.py"), "--capture"],
        input=json.dumps([size, r, p, color, normalized]),
        capture_output=True,
        check=True,
        text=True,
        timeout=15,
    )
    return json.loads(completed.stdout)


CUTS = {
    "vision": (0, 0),
    "redGate": (1, 0),
    "aligned": (1, 1),
    "depthLoop": (1, 4),
    "near": (2, 2),
    "jawLoop": (2, 4),
    "touch": (3, 3),
    "none": "none",
    "manual": "none",
}


@lru_cache(maxsize=1)
def transfer_code():
    report = json.loads((MODEL.parent / "docs/composition.json").read_text())
    if report["grasp"] != selected():
        raise ValueError
    return report["code"]


@lru_cache(maxsize=1)
def replay_gates():
    # Negative control: replay both gate signals from design scene one.
    scene = json.loads((MODEL.parent / "docs/composition.json").read_text())["design"][
        0
    ]["scene"]
    return run(
        *scene[:3],
        code=selected(),
        record=False,
        destination=scene[3:],
        wiring=transfer_code(),
    )["gates"]


def transfer_options(a):
    radius, pan = a["gr"], a["gp"]
    if (
        type(radius) not in (int, float)
        or type(pan) not in (int, float)
        or not 0.19 <= radius <= 0.235
        or not -0.8 <= pan <= 0.8
        or np.linalg.norm(xy(a["r"], a["p"]) - xy(radius, pan)) < 0.08
    ):
        raise ValueError
    redirect, release = transfer_code()
    controls = {
        "graspOnly": (0, 0),
        "noRedirect": (0, release),
        "noOpen": (redirect, 0),
        "clocked": (0, 0),
    }
    if a["cut"] not in controls:
        raise ValueError
    return (radius, pan), controls[a["cut"]]


def trial(settings):
    a = settings
    vals = [a[k] for k in ["size", "r", "p", "dx", "dy", "eta"]] + a["weights"]
    bounds = [(15, 22), (0.19, 0.235), (-0.8, 0.8), (-30, 30), (-30, 30), (0, 1)] + [
        (-40, 40)
    ] * 2
    if (
        a["size"] not in SIZES
        or len(vals) != len(bounds)
        or not all(
            type(v) in (float, int) and lo <= v <= hi
            for v, (lo, hi) in zip(vals, bounds)
        )
    ):
        raise ValueError
    if a.get("mode", "life") not in ("birth", "life", "place"):
        raise ValueError
    code = selected()
    placing = a.get("mode") == "place"
    if a.get("mode") == "birth" or placing:
        sensor = a.get("sensor", "ideal")
        cut = a["cut"]
        color = a["color"]
        if (
            (not placing and cut not in CUTS)
            or color not in ("red", "blue")
            or sensor not in ("ideal", "raw", "normalized")
        ):
            raise ValueError
        if placing:
            destination, control = transfer_options(a)
        obs, preview = (
            (None, None)
            if sensor == "ideal"
            else capture(*vals[:3], color, sensor == "normalized")
        )
        common = {"color": color, "observation": obs}
        if placing:
            common.update(destination=destination, code=code)
            return {
                "active": run(*vals[:5], wiring=transfer_code(), **common),
                "fixed": run(
                    *vals[:5],
                    wiring=control,
                    playback=replay_gates() if cut == "clocked" else None,
                    **common,
                ),
                "detected": obs is None or any(obs[1]),
                "preview": preview,
            }
        return {
            "active": run(*vals[:5], code=code, **common),
            "fixed": run(
                *vals[:5],
                code=None if cut == "manual" else code,
                cut=CUTS[cut],
                **common,
            ),
            "detected": obs is None or any(obs[1]),
            "preview": preview,
        }
    args = vals[:5]
    return {
        "active": run(*args, a["weights"], a["eta"], code=code),
        "fixed": run(*args, code=code),
    }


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
    return {"meshes": meshes, "parts": parts, "home": pose(d)}, data
