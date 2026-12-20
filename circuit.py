"""Binary threshold units. All coefficients are specified by hand."""

import numpy as np

# Columns: red contrast, aligned, near, bilateral touch, four previous outputs.
# Memory lasts only until the end of one encounter.
W = np.array(
    [
        [1, 0, 0, 0, 0, 0, 0, 0],  # orient
        [0, 1, 0, 0, 1, 2, 0, 0],  # descend
        [0, 0, 1, 0, 0, 1, 2, 0],  # close
        [0, 0, 0, 1, 0, 0, 1, 2],  # lift
    ],
    dtype=float,
)
THRESHOLDS = np.array([0.4, 1.5, 1.5, 1.5])
LINKS = {"vision": 0, "near": 2, "touch": 3}


class Reflex:
    def __init__(self, cut="none"):
        self.weights = W.copy()
        if cut != "none":
            i = LINKS[cut]
            self.weights[i, i] = 0
        self.state = np.zeros(4, dtype=bool)

    def step(self, rgb, matched, low, touch):
        r, g, b = rgb
        inputs = [r - 0.5 * (g + b), matched, low, touch == 2, *self.state]
        self.state = self.weights @ inputs > THRESHOLDS
        return self.state
