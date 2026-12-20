"""Fresh controller in every scene, paired interventions with a fixed seed."""

from sim import run, SIZES
import numpy as np
import csv
from pathlib import Path


def benchmark(n=60):
    rng = np.random.default_rng(76301)
    conditions = {
        "intact": {},
        "no_vision": dict(cut="vision"),
        "no_close": dict(cut="near"),
        "no_lift": dict(cut="touch"),
        "blue": dict(color="blue"),
        "offset": dict(dx=15, dy=-10),
    }
    rows = []
    for i in range(n):
        size = SIZES[i % 3]
        r, p = rng.uniform([0.19, -0.8], [0.235, 0.8])
        row = dict(size=size, r=r, p=p)
        for label, overrides in conditions.items():
            row[label] = int(run(size, r, p, **overrides)["success"])
        rows.append(row)
    with (Path(__file__).parent / "docs/benchmark.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print({k: sum(r[k] for r in rows) for k in conditions})


if __name__ == "__main__":
    benchmark()
