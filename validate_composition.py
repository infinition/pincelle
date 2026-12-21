"""Paired first-exposure transfers. Selection is complete before this run."""

import json
from concurrent.futures import ProcessPoolExecutor

import mujoco as mj
import numpy as np

from camera import EMPTY, detect, image
from compose_search import PATH, evaluate
from composition import RULES
from sim import SIZES, replay_gates, start, xy
from validate import save

CODE = json.loads(PATH.read_text())["code"]


def scenes(seed=381641):
    rng = np.random.default_rng(seed)
    for i in range(96):
        r, p = rng.uniform([0.19, -0.8], [0.235, 0.8])
        while True:
            gr, gp = rng.uniform([0.19, -0.8], [0.235, 0.8])
            if np.linalg.norm(xy(r, p) - xy(gr, gp)) >= 0.08:
                break
        yield i, SIZES[i % 3], r, p, gr, gp


def case(task):
    scene, observation = task
    i, size, r, p, gr, gp = scene

    def trial(wiring=CODE, **options):
        return evaluate(scene[1:], wiring, **options)

    a = trial()
    b = trial(observation=observation)
    random = np.random.default_rng(i + 77402).integers(len(RULES), size=2)
    return {
        "i": i,
        "size": size,
        "r": r,
        "p": p,
        "gr": gr,
        "gp": gp,
        "span_mm": round(1000 * np.linalg.norm(xy(r, p) - xy(gr, gp)), 2),
        "success": int(a["success"]),
        "raised": int(a["raised"]),
        "last_contact_mm": a["lastTouch"],
        "final_mm": a["distance"],
        "camera": int(b["success"]),
        "camera_raised": int(b["raised"]),
        "camera_seen": int(any(observation[1])),
        "camera_last_mm": b["lastTouch"],
        "camera_final_mm": b["distance"],
        "clocked": int(trial(playback=replay_gates())["success"]),
        "old": int(trial((0, 0))["success"]),
        "no_redirect": int(trial((0, CODE[1]))["success"]),
        "no_open": int(trial((CODE[0], 0))["success"]),
        "random": int(trial(random)["success"]),
        "quiet_blue": int(not trial(color="blue")["engaged"]),
    }


def tasks():
    conditions = list(scenes())
    for size in SIZES:
        m, _ = start(size, 0.218, 0)
        with mj.Renderer(m, 320, 320) as rr:
            for scene in conditions:
                if scene[1] != size:
                    continue
                _, d = start(*scene[1:4])
                yield scene, detect(image(rr, m, d, "red")) or EMPTY


if __name__ == "__main__":
    jobs = list(tasks())
    with ProcessPoolExecutor(4) as pool:
        rows = sorted(pool.map(case, jobs), key=lambda row: row["i"])
    save(rows, "composition_holdout.csv")
    for key in [
        "success",
        "raised",
        "camera",
        "camera_raised",
        "camera_seen",
        "clocked",
        "old",
        "no_redirect",
        "no_open",
        "random",
        "quiet_blue",
    ]:
        print(key, sum(r[key] for r in rows))
    for label, key in [("success", "last_contact_mm"), ("camera", "camera_last_mm")]:
        print(
            label,
            "release within target",
            sum(bool(r[label] and r[key] < 35) for r in rows),
        )
