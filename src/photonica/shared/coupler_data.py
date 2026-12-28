"""The kit's simulated 50/50 coupler, including off-target manufacturing.

Each file holds one combination of silicon thickness and width. Port numbers in
the files are the kit's: 1 upper left, 2 lower left, 3 upper right, 4 lower right.
"""

from functools import cache
from pathlib import Path

import numpy as np

DATA = Path(__file__).parent / "data" / "bdc"
THICKNESSES = (210, 220, 230)  # nm
WIDTHS = (480, 500, 520)  # nm
WAVELENGTHS = np.linspace(1.5, 1.6, 41)  # µm
PATHS = ((1, 3), (1, 4), (2, 3), (2, 4))
LIGHT_SPEED = 2.99792458e14  # µm/s


@cache
def coupler_table() -> np.ndarray:
    """Complex transmission indexed by thickness, width, wavelength, path."""
    return np.array(
        [
            [_read(DATA / f"t{thickness}_w{width}.sparam") for width in WIDTHS]
            for thickness in THICKNESSES
        ]
    )


def _read(path: Path) -> np.ndarray:
    lines = path.read_text().splitlines()
    blocks = {}
    row = 0
    while row < len(lines):
        out_port, _, _, in_port, *_ = lines[row].strip("()").split(",")
        count = int(lines[row + 1].strip("()").split(",")[0])
        values = np.array(
            [[float(v) for v in line.split()] for line in lines[row + 2 : row + 2 + count]]
        )
        blocks[int(in_port[-2]), int(out_port[-2])] = values
        row += 2 + count

    # Delay common to every path does not affect the result, so drop it. That
    # leaves slowly varying values that are safe to interpolate.
    reference = blocks[1, 3][:, 2]
    columns = []
    for key in PATHS:
        frequency, size, phase = blocks[key].T
        field = size * np.exp(1j * (phase - reference))
        columns.append(np.interp(WAVELENGTHS, (LIGHT_SPEED / frequency)[::-1], field[::-1]))
    return np.stack(columns, axis=-1)
