"""Reuse one set of heater settings with a different colour of laser."""

from dataclasses import replace

import numpy as np
from scipy.optimize import minimize_scalar

from photonica.shared.simulated_chip import SimulatedChip
from photonica.shared.tuning import Program


def realign(program: Program, chip: SimulatedChip, matrix, wavelength: float) -> Program:
    """Set the laser and detector phases for `wavelength`, leaving the heaters alone.

    Each colour has its own laser and detectors, so it gets its own alignment.
    """
    light = chip.matrix(program.phases, wavelength)
    overlap = light * np.asarray(matrix, dtype=float)

    def mismatch(second_input: float) -> float:
        return -np.abs(overlap @ np.exp([0, 1j * second_input])).sum()

    guesses = np.linspace(0, 2 * np.pi, 73)
    guess = min(guesses, key=mismatch)
    step = guesses[1]
    second_input = minimize_scalar(
        mismatch, bounds=(guess - step, guess + step), method="bounded"
    ).x
    sender = np.array([0.0, second_input])
    return replace(program, sender=sender, receiver=np.angle(overlap @ np.exp(1j * sender)))
