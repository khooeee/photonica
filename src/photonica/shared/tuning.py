"""Find the settings that make a chip apply a chosen matrix."""

from dataclasses import dataclass
from functools import cache

import jax
import jax.numpy as jnp
import numpy as np
from scipy.optimize import least_squares

from photonica.shared.simulated_chip import HEATERS, SimulatedChip, transfer_function

# A passive chip can only dim light. The target is shrunk so its strongest
# direction passes this fraction of the field, which leaves room for losses.
FULL_SCALE = 0.75
GOOD_ENOUGH = 1e-7
STARTS = 40


@dataclass(frozen=True)
class Program:
    """Settings for one matrix.

    `phases` are the heater delays. `sender` and `receiver` are the light phases
    used off the chip: the splitters add fixed delays between the two inputs and
    between the two outputs that no heater can reach.
    """

    phases: np.ndarray
    sender: np.ndarray
    receiver: np.ndarray
    shrink: float

    def applied_matrix(self, chip: SimulatedChip, wavelength: float = 1.55):
        """The matrix the chip applies once the light is converted to answers."""
        light = chip.matrix(self.phases, wavelength)
        aligned = np.exp(-1j * self.receiver)[:, None] * light * np.exp(1j * self.sender)
        return aligned.real / self.shrink


def tune(
    chip: SimulatedChip, matrix, seed: int = 0, nearby: Program | None = None
) -> Program:
    """Adjust the settings until the chip's response matches `matrix`.

    Starting from a `nearby` program keeps the heaters from jumping around when
    the matrix changes only a little.
    """
    matrix = np.asarray(matrix, dtype=float)
    shrink = FULL_SCALE / np.linalg.norm(matrix, 2)
    error, slope = _error_functions()
    known = (matrix * shrink, jnp.asarray(chip.offsets), chip.width, chip.thickness)

    # Phases wrap around, so some starting points get stuck. Retry until one works.
    rng = np.random.default_rng(seed)
    best = None
    for attempt_number in range(STARTS):
        start = rng.uniform(0, 2 * np.pi, len(HEATERS) + 3)
        if nearby is not None and attempt_number == 0:
            start = np.array([*nearby.phases, nearby.sender[1], *nearby.receiver])
        attempt = least_squares(
            error, start, jac=slope, args=known, xtol=1e-12, ftol=1e-12, gtol=1e-12
        )
        if best is None or attempt.cost < best.cost:
            best = attempt
        if best.cost < GOOD_ENOUGH**2:
            break
    phases, sender, receiver = _split(best.x)
    return Program(np.mod(phases, 2 * np.pi), np.array(sender), np.array(receiver), shrink)


def _split(settings):
    phases = settings[: len(HEATERS)]
    second_input, first_output, second_output = settings[len(HEATERS) :]
    return phases, jnp.array([0.0, second_input]), jnp.array([first_output, second_output])


@cache
def _error_functions():
    transfer = transfer_function()

    def error(settings, goal, offsets, width, thickness):
        phases, sender, receiver = _split(settings)
        light = transfer(phases + offsets, 1.55, width, thickness)
        wanted = jnp.exp(1j * receiver)[:, None] * goal * jnp.exp(-1j * sender)
        gap = light - wanted
        return jnp.concatenate([gap.real.ravel(), gap.imag.ravel()])

    return jax.jit(error), jax.jit(jax.jacfwd(error))
