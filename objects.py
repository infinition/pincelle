"""One-object transfer rig. The controller receives pixels and local sensors only."""

from dataclasses import dataclass

import mujoco as mj
import numpy as np
from scipy import ndimage

from circuit import Sparse
from fingers import split_robot
from sim import AXIS, HOME, HOME_RAD, MODEL, ik, pose, selected, xy

SHAPES = {
    "sphere": ("sphere", (1.0,)),
    "cube": ("box", (1.0, 1.0, 1.0)),
    "cylinder": ("cylinder", (1.0, 1.0)),
    "oval": ("ellipsoid", (1.35, 0.86, 1.0)),
    "bar": ("box", (1.72, 0.80, 1.0)),
}
COLOURS = {
    "red": (1, 0.025, 0.02),
    "blue": (0.04, 0.18, 1),
    "green": (0.06, 0.78, 0.26),
    "grey": (0.44, 0.44, 0.44),
}
LIGHTS = {"day": (1, 1, 1), "dim": (0.34, 0.34, 0.34), "warm": (1, 0.67, 0.40)}
HOME_ROLL = HOME[4]
N = 320


@dataclass(frozen=True)
class Case:
    shape: str = "bar"
    size: int = 18
    color: str = "green"
    light: str = "day"
    r: float = 0.218
    p: float = 0.21
    yaw: float = 0.23
    density: int = 700
    friction: float = 0.7
    seed: int = 17


def model_for(shape, size):
    kind, dimensions = SHAPES[shape]
    extent = " ".join(str(v * size / 1000) for v in dimensions)
    model = mj.MjModel.from_xml_string(
        f"""
    <mujoco><include file="split.xml"/>
    <compiler meshdir="{MODEL}/assets" angle="radian"/>
    <option timestep=".001" integrator="implicitfast" cone="elliptic" impratio="10" iterations="80"/>
    <visual><headlight active="0"/><quality shadowsize="1024" offsamples="2"/></visual>
    <worldbody>
      <camera name="overhead" pos=".18 0 .7" projection="orthographic" fovy=".4"/>
      <light name="key" pos=".38 -.32 .75" dir="-.25 .35 -1" type="directional" castshadow="true"/>
      <geom name="table" type="plane" size="1 1 .01" rgba=".37 .4 .44 1"/>
      <body name="ball"><freejoint/>
        <geom name="sphere" type="{kind}" size="{extent}" density="700" priority="1" friction=".7 .001 .00005" solref=".003 1" solimp=".96 .995 .001" condim="6"/>
      </body>
    </worldbody></mujoco>""",
        assets={"split.xml": split_robot().encode()},
    )
    # Conservative jaw torque bound and compliant position control. These
    # are simulation assumptions, not measurements from a particular servo.
    model.actuator_forcerange[5] = [-0.55, 0.55]
    model.actuator_gainprm[5, 0] = 42
    model.actuator_biasprm[5, 1:3] = [-42, -1.8]
    return model


def initialise(m, c):
    d = mj.MjData(m)
    tint = np.array(LIGHTS[c.light])
    m.light_diffuse[0] = 0.84 * tint
    m.light_ambient[0] = 0.26 * tint
    m.light_specular[0] = 0.12 * tint
    obj = m.geom("sphere")
    obj.rgba[:3] = COLOURS[c.color]
    obj.friction[0] = c.friction
    # Uniform density. Scale mass and all three principal inertias together.
    length = c.size / 1000
    kind, dims = SHAPES[c.shape]
    volume = (
        length**3
        * np.prod(dims)
        * {
            "sphere": 4 * np.pi / 3,
            "ellipsoid": 4 * np.pi / 3,
            "box": 8,
            "cylinder": 2 * np.pi,
        }[kind]
    )
    body = m.body("ball")
    body.inertia[:] *= volume * c.density / body.mass[0]
    body.mass[0] = volume * c.density
    mj.mj_setConst(m, d)
    d.qpos[6:9] = [*xy(c.r, c.p), length]
    d.qpos[9:13] = [np.cos(c.yaw / 2), 0, 0, np.sin(c.yaw / 2)]
    d.qpos[:6] = d.ctrl[:] = HOME
    mj.mj_forward(m, d)
    return d


def view(renderer, d):
    opt = mj.MjvOption()
    opt.geomgroup[3] = opt.sitegroup[3] = 0
    renderer.update_scene(d, camera="overhead", scene_option=opt)
    renderer.disable_depth_rendering()
    rgb = renderer.render().copy()
    renderer.enable_depth_rendering()
    depth = renderer.render().copy()
    return rgb, depth


def advance(m, d, goal):
    # Interpolate motor setpoints every 5 ms, controller samples every 30 ms.
    prev = d.ctrl.copy()
    for i in range(1, 7):
        d.ctrl[:] = prev + (goal - prev) * (i / 6)
        mj.mj_step(m, d, nstep=5)
    mj.mj_forward(m, d)


def scan(m, c, renderer):
    d = initialise(m, c)
    frames = [pose(d)]
    rgb, first = view(renderer, d)
    # Physically move the obstructing arm, never erase it in the sensor.
    for i in range(1, 61):
        q = HOME.copy()
        q[0] -= 0.46 * (1 - np.cos(i * np.pi / 30))
        advance(m, d, q)
        if i == 30:
            side, second = view(renderer, d)
        frames.append(pose(d))
    rng = np.random.default_rng(c.seed)
    heights = [700 - 1000 * z + rng.normal(0, 0.6, z.shape) for z in (first, second)]
    return {
        "data": d,
        "frames": frames,
        "rgb": rgb,
        "side": side,
        "first": heights[0],
        "fused": np.minimum(*heights),
    }


@dataclass(frozen=True)
class Aim:
    x: float
    y: float
    angle: float
    width: float


def silhouette(z):
    rows, cols = np.indices(z.shape)
    x = 180 + (cols + 0.5 - N / 2) * 400 / N
    y = (N / 2 - rows - 0.5) * 400 / N
    radius = np.hypot(x - AXIS * 1000, y)
    # Table calibration and workspace boundaries only. No object masks,
    # object radius, colour, yaw or simulator body positions.
    mask = (z > 4) & (z < 58) & (radius > 100) & (radius < 270) & (x > 85)
    labels, count = ndimage.label(mask)
    if not count:
        return None
    areas = np.bincount(labels.ravel())[1:]
    if areas.max() < 60:
        return None
    component = labels == 1 + areas.argmax()
    points = np.column_stack((x[component], y[component]))
    centre = points.mean(axis=0)
    radial = np.arctan2(centre[1], centre[0] - AXIS * 1000)
    offsets = np.deg2rad(np.arange(-90, 90, 2))
    directions = np.stack((np.cos(offsets + radial), np.sin(offsets + radial)))
    widths = np.ptp(points @ directions, axis=0) + 400 / N
    # Prefer the nearest wrist angle when several spans fit equally well.
    k = np.argmin(widths + 0.65 * np.abs(offsets))
    return Aim(*centre, float(radial + offsets[k]), float(widths[k]))


def commands(aim, adapt):
    if aim is None:
        return HOME_RAD, HOME[0], HOME_ROLL
    if not adapt:
        from sim import motor

        return (*motor(np.array([aim.x, aim.y])), HOME_ROLL)
    # SO-101: wrist axis 7.9 mm behind the nominal fixed-finger contact.
    # Rotate the closing axis across the short side of the silhouette.
    direction = np.array([np.cos(aim.angle), np.sin(aim.angle)])
    centre = np.array([aim.x, aim.y]) - [AXIS * 1000, 0]
    wrist = centre - (aim.width / 2 + 2 - 7.9) * direction
    pan = -np.arctan2(wrist[1], wrist[0])
    rad = AXIS + np.linalg.norm(wrist) / 1000 - 0.0079
    return np.clip(rad, 0.16, 0.237), pan, 0.0487 + aim.angle + pan


def contacts(m, d):
    target = m.geom("sphere").id
    touching = {
        i for contact in d.contact if target in contact.geom for i in contact.geom
    }
    return sum(
        m.geom(name).id in touching
        for name in ("gripper_tip", "moving_jaw_so101_v1_tip")
    )


def grip(m, d):
    force = np.zeros(6)
    peak = 0
    normal = [0.0, 0.0]
    for idx, contact in enumerate(d.contact):
        if m.geom("sphere").id not in contact.geom:
            continue
        for b in m.geom_bodyid[contact.geom]:
            if b in (6, 7):
                mj.mj_contactForce(m, d, idx, force)
                normal[b - 6] += force[0]
                peak = max(peak, -contact.dist * 1000)
    return max(normal), peak


def attempt(m, scan_data, aim, adapt=True, record=False):
    import copy

    d = copy.copy(scan_data["data"])
    frames = scan_data["frames"].copy() if record else []
    state = Sparse(selected())
    rad, pan, roll = commands(aim, adapt)
    x, h, a, j, w = HOME_RAD, 0.078, HOME[0], 0.65, HOME_ROLL
    height = d.qpos[8]
    streak = 0
    peak = penetration = 0.0
    signals = [[0] * 5 for _ in range(60)]
    phases = [["survey", 60]]
    forces = [0.0] * 61
    before = 0.0
    for tick in range(61, 201):
        centre = d.body("gripper").xpos
        matched = (
            abs(d.qpos[0] - pan) < 0.012
            and abs(d.qpos[4] - roll) < 0.025
            and abs(np.hypot(centre[0] - AXIS, centre[1]) + AXIS - 0.0079 - rad) < 0.002
        )
        low = d.site("gripperframe").xpos[2] < 0.020
        touch = contacts(m, d)
        orient, lower, close, lift = state.step_sensors(
            aim is not None, matched, low, touch
        )
        if orient:
            a += np.clip(pan - a, -0.043, 0.043)
            x += np.clip(rad - x, -0.003, 0.003)
            w += np.clip(roll - w, -0.062, 0.062)
        h += np.clip((0.078 if lift or not lower else 0.012) - h, -0.0035, 0.0035)
        j = max(0.025, j - 0.028) if close else min(0.65, j + 0.028)
        q = ik(round(float(x), 6), round(float(h), 6)).copy()
        q[0], q[4], q[5] = a, w, j
        advance(m, d, q)
        contact = contacts(m, d)
        force, depth = grip(m, d)
        if not close:
            before = max(before, force)
        forces.append(round(force, 2))
        penetration = max(penetration, depth)
        up = float(1000 * (d.qpos[8] - height))
        peak = max(peak, up)
        ok = contact == 2 and up > 40
        streak = streak + 1 if ok else 0
        if record:
            frames.append(pose(d))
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
            if phase == phases[-1][0]:
                phases[-1][1] = tick
            else:
                phases.append([phase, tick])
    return {
        "success": streak >= 12,
        "peak": round(peak, 2),
        "lift": round(up, 2),
        "force": max(forces),
        "before": round(float(before), 2),
        "penetration": round(float(penetration), 3),
        "frames": frames,
        "signals": signals,
        "forces": forces,
        "phases": phases,
        "engaged": aim is not None,
        "width": round(aim.width, 2) if aim else None,
        "roll": round(float(roll - HOME_ROLL), 4),
    }
