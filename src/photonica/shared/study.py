"""Measure how accurate many differently manufactured chips are."""

from dataclasses import dataclass, replace

import numpy as np

from photonica.shared.realign import realign
from photonica.shared.simulated_chip import HEATERS, SimulatedChip
from photonica.shared.tuning import tune

CHIPS = 40
MATRICES_PER_CHIP = 4
VECTORS_PER_MATRIX = 3
WIDTH_SPREAD = 7.0  # nm, assumed standard deviation
THICKNESS_SPREAD = 3.5  # nm, assumed standard deviation
WAVELENGTHS = np.linspace(1.52, 1.58, 25)  # µm
DRIVE_BITS = (6, 8, 10, 12)


@dataclass(frozen=True)
class Study:
    exact: np.ndarray  # correct answers
    untuned: np.ndarray  # chip answers using the settings for a perfect chip
    tuned: np.ndarray  # chip answers after tuning that chip
    colour_error: np.ndarray  # matrix error, programs by wavelengths
    drive_error: np.ndarray  # matrix error, programs by drive bits


def random_chip(rng) -> SimulatedChip:
    return SimulatedChip(
        width=float(np.clip(rng.normal(500, WIDTH_SPREAD), 480, 520)),
        thickness=float(np.clip(rng.normal(220, THICKNESS_SPREAD), 210, 230)),
        offsets=rng.uniform(0, 2 * np.pi, len(HEATERS)),
    )


def run_study(seed: int = 0) -> Study:
    rng = np.random.default_rng(seed)
    perfect = SimulatedChip()
    exact, untuned, tuned, colour_error, drive_error = [], [], [], [], []
    for _ in range(CHIPS):
        chip = random_chip(rng)
        for _ in range(MATRICES_PER_CHIP):
            matrix = rng.uniform(-1, 1, (2, 2))
            vectors = rng.uniform(-1, 1, (2, VECTORS_PER_MATRIX))
            program = tune(chip, matrix)
            exact.append(matrix @ vectors)
            untuned.append(tune(perfect, matrix).applied_matrix(chip) @ vectors)
            tuned.append(program.applied_matrix(chip) @ vectors)
            colour_error.append(
                [
                    _error(realign(program, chip, matrix, w).applied_matrix(chip, w), matrix)
                    for w in WAVELENGTHS
                ]
            )
            drive_error.append(
                [_error(_round(program, b).applied_matrix(chip), matrix) for b in DRIVE_BITS]
            )
    return Study(
        *(np.ravel(answers) for answers in (exact, untuned, tuned)),
        np.array(colour_error),
        np.array(drive_error),
    )


def _error(applied, matrix) -> float:
    """Largest possible answer error, relative to the largest possible answer."""
    return np.linalg.norm(applied - matrix, 2) / np.linalg.norm(matrix, 2)


def _round(program, bits: int):
    step = 2 * np.pi / 2**bits
    return replace(program, phases=np.round(program.phases / step) * step)
