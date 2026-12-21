import json
import unittest

import numpy as np

from compose_search import DESIGN, PATH, evaluate, filter_scene
from sim import selected


class Composition(unittest.TestCase):
    def test_selected(self):
        report = json.loads(PATH.read_text())
        self.assertEqual(report["grasp"], selected())
        for scene in DESIGN:
            result = evaluate(scene, report["code"])
            self.assertTrue(result["success"])
            self.assertEqual(result["next"], [0.0, 0.0])
            self.assertLess(result["distance"], 35)
            self.assertGreater(result["peak"], 40)

    def test_grouping(self):
        best = json.loads(PATH.read_text())["code"]
        candidates = np.array(
            [best, [0, 0], [1, 1], [0, best[1]], [best[0], 0], [2, 1], [1, 2]]
        )
        scene = DESIGN[0]
        direct = [
            code.tolist() for code in candidates if evaluate(scene, code)["success"]
        ]
        grouped, _ = filter_scene(candidates, scene)
        self.assertEqual(sorted(direct), sorted(grouped.tolist()))
