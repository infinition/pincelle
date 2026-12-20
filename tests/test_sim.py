import unittest
from sim import run, trial, update
import numpy as np


def setup(**kwargs):
    return (
        dict(size=18, r=0.218, p=0.18, dx=22, dy=-14, eta=0.5, weights=[0] * 5) | kwargs
    )


class Learning(unittest.TestCase):
    def test_paired(self):
        a = setup()
        for i in range(6):
            pair = trial(a)
            if not i:
                ref = pair["fixed"]
                self.assertEqual(ref["frames"], pair["active"]["frames"])
            self.assertEqual(pair["fixed"], ref)
            a["weights"] = pair["active"]["next"]
        self.assertFalse(ref["success"])
        self.assertTrue(pair["active"]["success"])
        self.assertLess(pair["active"]["error"], 1)
        elsewhere = trial(a | dict(p=-0.52, r=0.21, eta=0))["active"]
        self.assertTrue(elsewhere["success"])
        self.assertEqual(elsewhere["next"], a["weights"])

    def test_freeze(self):
        result = trial(setup(eta=0))
        self.assertEqual(result["active"], result["fixed"])

    def test_size_context(self):
        w = [0] * 5
        for size in (18, 15, 22):
            for _ in range(6):
                a = run(size, 0.218, 0.18, 0, 0, w, 0.5)
                w = a["next"]
            self.assertTrue(a["success"])
        self.assertGreater(w[2], w[3])
        self.assertGreater(w[3], w[4])
        self.assertTrue(run(18, 0.218, 0.18, 0, 0, w, 0)["success"])

    def test_feedback(self):
        self.assertEqual(
            update([0] * 5, 0.5, 18, np.array([20, 10]), False), [10, 5, 0, 0, 0]
        )
        self.assertTrue(run(22, 0.218, 0.18, 0, 0, [0] * 5, 0)["success"])

    def test_input(self):
        for error in [
            dict(dx=31),
            dict(eta=-1),
            dict(size=19),
            dict(weights=[0]),
            dict(p=float("nan")),
        ]:
            with self.assertRaises(ValueError):
                trial(setup(**error))
