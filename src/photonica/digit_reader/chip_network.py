"""Run the digit reader's multiplications on the simulated chip, two by two."""

from functools import cache, lru_cache

import numpy as np

from photonica.digit_reader.network import Network, trained_network
from photonica.shared.simulated_chip import HEATERS, SimulatedChip
from photonica.shared.tuning import Program, tune

PERFECT = (500.0, 220.0, (0.0,) * len(HEATERS))
ChipKey = tuple[float, float, tuple[float, ...]]  # width, thickness and heater offsets


@cache
def chip_steps() -> list[tuple[int, int, int]]:
    """Every 2x2 piece of the two matrices: which matrix, first row, first column."""
    return [
        (layer, row, column)
        for layer, weights in enumerate(trained_network().weights)
        for row in range(0, weights.shape[0], 2)
        for column in range(0, weights.shape[1], 2)
    ]


@lru_cache(maxsize=16)
def programs_for(tuned_chip: ChipKey) -> list[Program]:
    """Heater settings for every step, found by tuning this chip."""
    weights = trained_network().weights
    chip = as_chip(tuned_chip)
    starts = [None] * len(chip_steps())
    if tuned_chip != PERFECT:
        starts = programs_for(PERFECT)
    return [
        tune(chip, weights[layer][row : row + 2, column : column + 2], nearby=start)
        for (layer, row, column), start in zip(chip_steps(), starts, strict=True)
    ]


@lru_cache(maxsize=64)
def network_on_chip(chip: ChipKey, tuned_chip: ChipKey) -> Network:
    """The digit reader with the matrices `chip` really applies.

    Its heaters use the settings found for `tuned_chip`, right or wrong.
    """
    network, simulated = trained_network(), as_chip(chip)
    applied = [np.empty_like(weights) for weights in network.weights]
    for (layer, row, column), program in zip(chip_steps(), programs_for(tuned_chip), strict=True):
        piece = program.applied_matrix(simulated)
        applied[layer][row : row + 2, column : column + 2] = piece
    return network.with_weights(applied)


def as_chip(key: ChipKey) -> SimulatedChip:
    width, thickness, offsets = key
    return SimulatedChip(width, thickness, np.array(offsets))
