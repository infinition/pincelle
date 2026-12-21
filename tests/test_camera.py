import unittest

import numpy as np

from camera import EMPTY, detect
from circuit import Sparse
from sim import CUTS, run, selected


class Camera(unittest.TestCase):
    def test_corrected_colour(self):
        image = np.zeros((320, 320, 3), dtype=np.uint8)
        self.assertIsNone(detect(image))
        image[150:170, 180:200, :] = [96, 5, 5]
        pos, raw = detect(image, False)
        calibrated, normalized = detect(image)
        np.testing.assert_allclose(pos, [217.5, 0])
        np.testing.assert_allclose(pos, calibrated)
        self.assertLess(raw[0], 0.4)
        self.assertEqual(normalized[0], 1)

    def test_perception_independent_of_label(self):
        def simulate(obs):
            return run(18, 0.218, 0.2, code=selected(), observation=obs, record=False)

        self.assertFalse(simulate(EMPTY)["engaged"])
        self.assertFalse(simulate(([214, -36], [0.01, 0.1, 1]))["engaged"])
        self.assertFalse(simulate(([192, 62], [1, 0, 0]))["success"])
        self.assertTrue(simulate(([214, -36], [1, 0, 0]))["success"])

    def test_all_edges_available(self):
        code = selected()
        w = Sparse(code).w
        self.assertEqual(
            set(map(tuple, np.argwhere(w))),
            {v for v in CUTS.values() if isinstance(v, tuple)},
        )
        for edge in np.argwhere(w):
            copy = w.copy()
            copy[tuple(edge)] = 0
            np.testing.assert_array_equal(Sparse(code, tuple(edge)).w, copy)
