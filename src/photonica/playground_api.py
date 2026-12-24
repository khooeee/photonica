"""What the playground page can ask the simulator. Takes and returns plain JSON values."""

from dataclasses import replace

import numpy as np

from photonica.chip_shapes import chip_shapes
from photonica.light_map import light_map
from photonica.realign import realign
from photonica.simulated_chip import HEATERS, SimulatedChip
from photonica.study import random_chip
from photonica.tuning import Program, tune

TUNED_WAVELENGTH = 1.55


def new_chip(request: dict) -> dict:
    """A perfect chip, or one with random manufacturing errors."""
    chip = random_chip(np.random.default_rng()) if request["flawed"] else SimulatedChip()
    return {
        "width": chip.width,
        "thickness": chip.thickness,
        "offsets": list(map(float, chip.offsets)),
    }


def draw_chip(_: dict) -> dict:
    """The outlines of the real chip."""
    return chip_shapes()


def tune_chip(request: dict) -> dict:
    """Heater settings for a matrix, close to the current ones when possible."""
    matrix = _matrix(request)
    if not matrix.any():
        raise ValueError("The matrix needs at least one number that isn't zero.")
    current = request.get("program")
    program = tune(_chip(request), matrix, nearby=_program(current) if current else None)
    return {
        "phases": program.phases.tolist(),
        "sender": program.sender.tolist(),
        "receiver": program.receiver.tolist(),
        "shrink": float(program.shrink),
    }


def run_chip(request: dict) -> dict:
    """Send the inputs through the chip with the heaters where the user left them."""
    chip, matrix = _chip(request), _matrix(request)
    inputs = np.array(request["inputs"], dtype=float)
    wavelength = float(request["wavelength"])
    program = _program(request["program"])
    if abs(wavelength - TUNED_WAVELENGTH) > 1e-9:
        program = realign(program, _chip(request, "tunedChip"), matrix, wavelength)
    program = replace(program, phases=_numbers(request["phases"], len(HEATERS)))

    applied = program.applied_matrix(chip, wavelength)
    light = inputs * np.exp(1j * program.sender)
    return {
        "matrix": applied.tolist(),
        "answer": (applied @ inputs).tolist(),
        "correct": (matrix @ inputs).tolist(),
        "light": light_map(chip, program.phases, light, wavelength),
    }


def _chip(request: dict, name: str = "chip") -> SimulatedChip:
    chip = request[name]
    offsets = _numbers(chip["offsets"], len(HEATERS))
    return SimulatedChip(float(chip["width"]), float(chip["thickness"]), offsets)


def _program(values: dict) -> Program:
    return Program(
        _numbers(values["phases"], len(HEATERS)),
        _numbers(values["sender"], 2),
        _numbers(values["receiver"], 2),
        float(values["shrink"]),
    )


def _matrix(request: dict) -> np.ndarray:
    return _numbers(request["matrix"], 4).reshape(2, 2)


def _numbers(values, count: int) -> np.ndarray:
    numbers = np.array(values, dtype=float).ravel()
    if len(numbers) != count or not np.isfinite(numbers).all():
        raise ValueError(f"Expected {count} numbers.")
    return numbers
