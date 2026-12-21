"""Enumerate the sparse family using deterministic closed-loop trace equivalence."""

import json
from itertools import product
from pathlib import Path

import numpy as np

from circuit import RULES, SPARSE_T, SPARSE_W
from sim import run

# Design conditions only. No test cases or reference traces enter the search.
DESIGN = [
    (18, 0.206, -0.5, "blue"),  # initially aligned, even with no orientation response
    (18, 0.218, 0.2, "blue"),
    (18, 0.218, 0.2, "red"),
    (15, 0.192, -0.72, "red"),
    (22, 0.233, 0.77, "red"),
    (18, 0.206, -0.5, "red"),
]
PATH = Path(__file__).parent / "docs/discovery.json"


def equivalent(result):
    # With identical output histories the physics and the next sensor sample
    # are identical by induction. Check every rule against that history.
    x = np.array(result["sensors"])
    y = np.array(result["signals"])[:, [0, 1, 2, 4]]
    previous = np.vstack([np.zeros((1, 4)), y[:-1]])
    raw = x @ SPARSE_W[:, :4].T
    pred = raw[:, None, :] + previous[:, :, None] * SPARSE_W[:, 4] >= SPARSE_T
    return (pred == y[:, :, None]).all(axis=0)


def filter_scene(codes, scene):
    size, r, p, color = scene
    if color == "blue":
        # A negative must never engage any motor. Its only accepted history
        # is therefore the history of the fully disconnected circuit.
        quiet = run(size, r, p, color=color, code=[0] * 4, record=False)
        return codes[equivalent(quiet)[np.arange(4), codes].all(axis=1)], 1
    keep = []
    simulations = 0
    while len(codes):
        result = run(size, r, p, color=color, code=codes[0], record=False)
        simulations += 1
        table = equivalent(result)
        same = table[np.arange(4), codes].all(axis=1)
        assert same[0]
        if result["success"]:
            keep.append(codes[same])
        codes = codes[~same]
    return np.vstack(keep) if keep else np.empty((0, 4), int), simulations


def discover():
    codes = np.array(list(product(range(len(RULES)), repeat=4)), dtype=np.int8)
    report = {"count": len(codes), "design": []}
    for scene in DESIGN:
        codes, replays = filter_scene(codes, scene)
        row = {"scene": scene, "simulations": replays, "survivors": len(codes)}
        print(row, flush=True)
        report["design"].append(row)
        if not len(codes):
            raise RuntimeError(row)
    cost = np.array([len(inputs) + int(latch) for inputs, latch in RULES])[codes].sum(
        axis=1
    )
    best = codes[cost == cost.min()]
    report.update(
        edges=int(cost.min()),
        ties=len(best),
        code=best[0].tolist(),
        rules=[RULES[i] for i in best[0]],
    )
    return report


if __name__ == "__main__":
    result = discover()
    PATH.write_text(json.dumps(result, indent=2) + "\n")
    print(result["code"], result["rules"])
