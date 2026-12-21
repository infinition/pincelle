"""Select gate connections on physical outcomes only."""

import json
from itertools import product
from pathlib import Path

import numpy as np

from composition import INPUTS, OUTPUTS, RULES, alternative_rules
from sim import run, selected

DESIGN = [
    (18, 0.218, 0.2, 0.218, -0.55),
    (15, 0.206, -0.63, 0.222, 0.52),
    (22, 0.232, 0.67, 0.193, -0.38),
    (18, 0.192, -0.37, 0.233, 0.76),
]
PATH = Path(__file__).parent / "docs/composition.json"


def evaluate(scene, wiring, **kwargs):
    size, r, p, gr, gp = scene
    return run(
        size,
        r,
        p,
        destination=(gr, gp),
        code=selected(),
        wiring=wiring,
        record=False,
        **kwargs,
    )


def filter_scene(codes, scene):
    keep = []
    simulations = 0
    while len(codes):
        trace = evaluate(scene, codes[0])
        table = alternative_rules(trace)
        same = table[np.arange(len(OUTPUTS)), codes].all(axis=1)
        assert same[0]
        if trace["success"]:
            keep.append(codes[same])
        simulations += 1
        codes = codes[~same]
    return np.vstack(keep) if keep else np.empty((0, len(OUTPUTS)), int), simulations


def search():
    codes = np.array(
        list(product(range(len(RULES)), repeat=len(OUTPUTS))), dtype=np.int16
    )
    report = {"count": len(codes), "design": [], "grasp": selected()}
    for scene in DESIGN:
        codes, replays = filter_scene(codes, scene)
        row = {"scene": scene, "simulations": replays, "survivors": len(codes)}
        report["design"].append(row)
        print(row, flush=True)
        if not len(codes):
            return report
    cost = np.array([len(inputs) + int(latch) for inputs, latch in RULES])[codes].sum(
        axis=1
    )
    minimal = codes[cost == cost.min()]
    best = minimal[0].tolist()
    report.update(
        edges=int(cost.min()),
        ties=len(minimal),
        code=best,
        rules={
            label: {"inputs": [INPUTS[i] for i in RULES[k][0]], "latch": RULES[k][1]}
            for label, k in zip(OUTPUTS, best)
        },
    )
    return report


if __name__ == "__main__":
    report = search()
    PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(report)
