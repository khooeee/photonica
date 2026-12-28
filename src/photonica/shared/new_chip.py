"""Create a simulated chip for Playground or Digit reader."""

import numpy as np

from photonica.shared.simulated_chip import SimulatedChip
from photonica.shared.study import random_chip


def new_chip(request: dict) -> dict:
    """A perfect chip, or one with random manufacturing errors."""
    chip = random_chip(np.random.default_rng()) if request["flawed"] else SimulatedChip()
    return {
        "width": chip.width,
        "thickness": chip.thickness,
        "offsets": list(map(float, chip.offsets)),
    }
