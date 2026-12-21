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

    def test_timing_and_controls(self):
        from sim import trial

        config = {
            "size": 18,
            "r": 0.218,
            "p": 0.38,
            "gr": 0.22,
            "gp": -0.65,
            "dx": 0,
            "dy": 0,
            "eta": 0.5,
            "weights": [30, 30],
            "mode": "place",
            "color": "red",
            "sensor": "ideal",
            "cut": "clocked",
        }
        for cut in ("clocked", "graspOnly", "noOpen", "noRedirect"):
            pair = trial({**config, "cut": cut})
            a = pair["active"]
            self.assertTrue(a["success"])
            self.assertLess(a["lastTouch"], 35)
            self.assertFalse(pair["fixed"]["success"])
            self.assertEqual(len(a["frames"]), 181)
            self.assertEqual(a["next"], [0.0, 0.0])
        reference = trial({**config, "p": 0.2, "gr": 0.218, "gp": -0.55})
        self.assertEqual(reference["active"]["frames"], reference["fixed"]["frames"])
        blue = trial({**config, "color": "blue"})
        self.assertFalse(blue["active"]["engaged"])
        self.assertFalse(blue["active"]["success"])
        for bad in [{"gp": 0.39}, {"gr": 0.3}, {"gp": float("nan")}, {"cut": "manual"}]:
            with self.assertRaises(ValueError):
                trial({**config, **bad})
