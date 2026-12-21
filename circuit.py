"""Binary threshold units. All coefficients are specified by hand."""

from itertools import combinations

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
LINKS = {"vision": 0, "aligned": 1, "near": 2, "touch": 3}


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


# Sparse family, independent of the reference matrix. Each motor can be
# disconnected, driven by one sensor or the conjunction of two, with or
# without a recurrent self-connection. All sensor weights are one.
RULES = [((), False)] + [
    (sources, latch)
    for n in (1, 2)
    for sources in combinations(range(4), n)
    for latch in (False, True)
]


def rule_table():
    w = np.zeros((len(RULES), 5), dtype=int)
    threshold = np.ones(len(RULES), dtype=int)
    for i, (sources, latch) in enumerate(RULES):
        w[i, list(sources)] = 1
        threshold[i] = max(1, len(sources))
        w[i, 4] = threshold[i] * latch
    return w, threshold


SPARSE_W, SPARSE_T = rule_table()


class Sparse:
    def __init__(self, code, cut="none"):
        self.code = list(code)
        self.w = SPARSE_W[self.code].copy()
        self.t = SPARSE_T[self.code]
        if isinstance(cut, tuple):
            self.w[cut] = 0
        elif cut != "none":
            i = LINKS[cut]
            self.w[i, i] = 0
        self.state = np.zeros(4, dtype=bool)

    def step(self, rgb, matched, low, touch):
        r, g, b = rgb
        return self.step_sensors(r - 0.5 * (g + b) > 0.4, matched, low, touch)

    def step_sensors(self, present, matched, low, touch):
        sensors = [present, matched, low, touch == 2]
        self.state = self.w[:, :4] @ sensors + self.w[:, 4] * self.state >= self.t
        return self.state
