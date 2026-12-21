"""Paired holdout. Run only after freezing docs/discovery.json."""

import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from circuit import RULES, Sparse
from discover import PATH
from sim import SIZES, run

DOCS = Path(__file__).parent / "docs"
CODE = json.loads(PATH.read_text())["code"]
EDGES = [tuple(v) for v in np.argwhere(Sparse(CODE).w)]
N = 96
SEED = 215031


def scenes(seed=SEED):
    rng = np.random.default_rng(seed)
    for i in range(N):
        r, p = rng.uniform([0.19, -0.8], [0.235, 0.8])
        yield (i, SIZES[i % 3], r, p)


def case(s):
    i, size, r, p = s

    def trial(**kwargs):
        return run(size, r, p, record=False, **{"code": CODE, **kwargs})

    row = {"i": i, "size": size, "r": r, "p": p}
    a = trial()
    row["selected"] = int(a["success"])
    row["manual"] = int(trial(code=None)["success"])
    row["quiet_blue"] = int(not trial(color="blue")["engaged"])
    rng = np.random.default_rng(SEED + 1 + i)
    random_code = rng.integers(len(RULES), size=4).tolist()
    row["random"] = int(trial(code=random_code)["success"])
    row["random_code"] = ".".join(map(str, random_code))
    for edge in EDGES:
        row[f"cut_{edge[0]}_{edge[1]}"] = int(trial(cut=edge)["success"])
    for dx in [3, 6, 9, 15]:
        row[f"bias_{dx}"] = int(trial(dx=dx, dy=-dx * 2 / 3)["success"])
    # Five updates, then a different position with learning frozen.
    w = [0, 0]
    for _ in range(5):
        a = trial(dx=15, dy=-10, weights=w, eta=0.5)
        w = a["next"]
    new_p = -p

    def probe(weights):
        return run(size, r, new_p, 15, -10, weights, 0, code=CODE, record=False)

    frozen = probe(w)
    baseline = probe([0, 0])
    row.update(
        memory=int(frozen["success"]),
        reset=int(baseline["success"]),
        error_mm=frozen["error"],
        reset_mm=baseline["error"],
        wx=w[0],
        wy=w[1],
    )
    return row


def save(rows, name):
    with (DOCS / name).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(case, scenes()))
    save(rows, "holdout.csv")
    print(
        {
            k: sum(r[k] for r in rows)
            for k in rows[0]
            if k not in ("i", "r", "size", "p", "random_code", "wx", "wy")
        }
    )
