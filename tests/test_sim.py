import unittest

from sim import run, trial


def setup(**kwargs):
    return {
        "size": 18,
        "r": 0.218,
        "p": 0.18,
        "dx": 22,
        "dy": -14,
        "eta": 0.5,
        "weights": [0] * 2,
    } | kwargs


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
        self.assertLess(pair["active"]["error"], 3)
        elsewhere = trial(a | {"p": -0.52, "r": 0.21, "eta": 0})["active"]
        self.assertTrue(elsewhere["success"])
        self.assertEqual(elsewhere["next"], a["weights"])

    def test_freeze(self):
        result = trial(setup(eta=0))
        self.assertEqual(result["active"], result["fixed"])

    def test_input(self):
        for error in [
            {"dx": 31},
            {"eta": -1},
            {"size": 19},
            {"weights": [0]},
            {"p": float("nan")},
        ]:
            with self.assertRaises(ValueError):
                trial(setup(**error))

    def test_innate(self):
        for size in (15, 18, 22):
            self.assertTrue(run(size, 0.218, 0.2)["success"])
        for cut in ("touch", "near", "vision"):
            pair = trial(
                setup(mode="birth", dx=0, dy=0, color="red", cut=cut, weights=[10, -30])
            )
            self.assertTrue(pair["active"]["success"])
            self.assertEqual(pair["active"]["next"], [0, 0])
            self.assertFalse(pair["fixed"]["success"])
        blue = run(18, 0.218, 0.18, color="blue")
        self.assertFalse(blue["success"])
        self.assertFalse(any(sum(i) for i in blue["signals"]))
