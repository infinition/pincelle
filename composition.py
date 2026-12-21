"""Sensor-to-gate wiring. No phase counter or prescribed sequence."""

from itertools import combinations

import numpy as np

INPUTS = ("red", "aligned", "near", "touch", "high", "atGoal")
OUTPUTS = ("redirect", "open")
RULES = [((), False)] + [
    (s, latch)
    for n in (1, 2)
    for s in combinations(range(len(INPUTS)), n)
    for latch in (False, True)
]


class Gates:
    def __init__(self, code):
        self.rules = [RULES[i] for i in code]
        self.state = [False] * len(code)

    def step(self, inputs):
        self.state = [
            int(
                (latch and prev)
                or (sources and all(inputs[i] for i in sources))
                or False
            )
            for (sources, latch), prev in zip(self.rules, self.state)
        ]
        return self.state


def alternative_rules(trace):
    """Check all rules on each recorded sensor/output history."""
    x = np.array(trace["inputs"], dtype=bool)
    y = np.array(trace["gates"], dtype=bool)
    previous = np.vstack([np.zeros((1, y.shape[1]), bool), y[:-1]])
    predictions = np.zeros((len(y), y.shape[1], len(RULES)), bool)
    for i, (sources, latch) in enumerate(RULES[1:], start=1):
        predictions[:, :, i] = x[:, sources].all(axis=1, keepdims=True) | (
            latch & previous
        )
    return (predictions == y[:, :, None]).all(axis=0)
