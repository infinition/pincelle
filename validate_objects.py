"""Paired first-encounter comparison. Run on the main thread for GLFW."""

import csv
from dataclasses import asdict, replace
from pathlib import Path

import mujoco as mj
import numpy as np

from objects import (
    COLOURS,
    LIGHTS,
    SHAPES,
    Case,
    N,
    attempt,
    model_for,
    scan,
    silhouette,
)
from sim import SIZES, xy


def scenes():
    rng = np.random.default_rng(625109)
    for size in SIZES:
        for i in range(8):
            yield Case(
                size=size,
                r=round(rng.uniform(0.19, 0.235), 5),
                p=round(rng.uniform(-0.8, 0.8), 5),
                yaw=round(rng.uniform(-np.pi / 2, np.pi / 2), 5),
                density=int(rng.choice([450, 700, 950])),
                friction=float(rng.choice([0.35, 0.65, 0.95])),
                light=list(LIGHTS)[(i + size // 3) % 3],
                color=list(COLOURS)[i % 4],
                seed=int(rng.integers(1, 1000000)),
            )


def row(m, c, renderer, check):
    shots = scan(m, c, renderer)
    record = asdict(c)
    record["mass_g"] = round(m.body("ball").mass[0] * 1000, 3)
    record["mean_rgb"] = round(shots["rgb"].mean(), 2)
    if check:
        other = scan(
            m,
            replace(
                c,
                color="grey" if c.color != "grey" else "blue",
                light="dim" if c.light != "dim" else "day",
            ),
            renderer,
        )
        assert not np.array_equal(other["rgb"], shots["rgb"])
        assert np.array_equal(other["fused"], shots["fused"])
        initialise_again = scan(m, c, renderer)
        shots = initialise_again
    record["relit"] = int(check)
    for name, key, adapt in [
        ("single", "first", True),
        ("centre", "fused", False),
        ("width", "fused", True),
    ]:
        aim = silhouette(shots[key])
        t = attempt(m, shots, aim, adapt)
        record[name] = int(t["success"])
        record[name + "_err"] = (
            round(np.linalg.norm([aim.x, aim.y] - 1000 * xy(c.r, c.p)), 2)
            if aim
            else ""
        )
        for k in ["lift", "force", "penetration", "before", "width"]:
            record[name + "_" + k] = t[k]
    return record


if __name__ == "__main__":
    cases = list(scenes())
    with (Path(__file__).parent / "docs/objects.csv").open("w", newline="") as f:
        writer = None
        for shape in SHAPES:
            for size in SIZES:
                m = model_for(shape, size)
                with mj.Renderer(m, N, N) as renderer:
                    for i, c in enumerate(x for x in cases if x.size == size):
                        results = row(m, replace(c, shape=shape), renderer, i == 0)
                        if writer is None:
                            writer = csv.DictWriter(
                                f, fieldnames=results, lineterminator="\n"
                            )
                            writer.writeheader()
                        writer.writerow(results)
                        f.flush()
                print(shape, size, flush=True)
