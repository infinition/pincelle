import json
import unittest

import numpy as np

from circuit import RULES, Sparse
from discover import DESIGN, PATH, filter_scene
from sim import run


class Discovery(unittest.TestCase):
    def test_artifact(self):
        report = json.loads(PATH.read_text())
        self.assertEqual(len(RULES) ** 4, report["count"])
        code = report["code"]
        self.assertEqual(np.count_nonzero(Sparse(code).w), report["edges"])
        for size, r, p, color in DESIGN:
            trace = run(size, r, p, color=color, code=code)
            self.assertTrue(
                trace["success"] if color == "red" else not trace["engaged"]
            )
            self.assertEqual(trace["next"], [0.0, 0.0])

    def test_equivalence_against_direct_simulation(self):
        code = json.loads(PATH.read_text())["code"]
        rng = np.random.default_rng(42)
        samples = np.vstack(
            [rng.integers(len(RULES), size=(10, 4)), code, [0] * 4, [1] * 4]
        )
        for scene in [DESIGN[0], DESIGN[2]]:
            size, r, p, color = scene
            expected = []
            for sample in samples:
                result = run(size, r, p, color=color, code=sample, record=False)
                passed = result["success"] if color == "red" else not result["engaged"]
                if passed:
                    expected.append(sample.tolist())
            actual, _ = filter_scene(samples, scene)
            self.assertEqual(sorted(expected), sorted(actual.tolist()))
