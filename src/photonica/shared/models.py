"""How light behaves in each component. Names match the drawn components."""

import jax.numpy as jnp
import sax
from jax.scipy.ndimage import map_coordinates

from photonica.shared.coupler_data import THICKNESSES, WAVELENGTHS, WIDTHS, coupler_table

INDEX = 2.38  # effective index of the kit's 500 x 220 nm waveguide at 1.55 µm
GROUP_INDEX = 4.30
LOSS_DB_PER_CM = 3.0
BEND_LENGTH = 16.637  # µm, the kit's 10 µm radius Euler bend


def straight(wl=1.55, length=10.0) -> sax.SDict:
    index = INDEX - (wl - 1.55) * (GROUP_INDEX - INDEX) / 1.55
    size = 10 ** (-LOSS_DB_PER_CM * length * 1e-4 / 20)
    return sax.reciprocal(
        {("o1", "o2"): size * jnp.exp(2j * jnp.pi * index * length / wl)}
    )


def bend_euler(wl=1.55) -> sax.SDict:
    return straight(wl=wl, length=BEND_LENGTH)


def straight_heater_metal(wl=1.55, length=10.0, phase=0.0) -> sax.SDict:
    """A waveguide under a heater. `phase` is the added delay in radians at 1.55 µm."""
    passive = straight(wl=wl, length=length)
    delay = jnp.exp(1j * phase * 1.55 / wl)
    return {ports: value * delay for ports, value in passive.items()}


def ebeam_bdc_te1550(wl=1.55, thickness=220.0, width=500.0) -> sax.SDict:
    """The 50/50 coupler, interpolated between the kit's manufacturing cases."""
    table = jnp.asarray(coupler_table())
    position = [
        (thickness - THICKNESSES[0]) / (THICKNESSES[1] - THICKNESSES[0]),
        (width - WIDTHS[0]) / (WIDTHS[1] - WIDTHS[0]),
        (wl - WAVELENGTHS[0]) / (WAVELENGTHS[1] - WAVELENGTHS[0]),
    ]
    points = [jnp.asarray(p, dtype=float) for p in position]

    def path(index):
        values = table[..., index]
        real = map_coordinates(values.real, points, order=1, mode="nearest")
        imaginary = map_coordinates(values.imag, points, order=1, mode="nearest")
        return real + 1j * imaginary

    # The drawing calls upper left o2, lower left o1, upper right o3, lower right o4.
    return sax.reciprocal(
        {
            ("o2", "o3"): path(0),
            ("o2", "o4"): path(1),
            ("o1", "o3"): path(2),
            ("o1", "o4"): path(3),
        }
    )


def ebeam_terminator_te1550() -> sax.SDict:
    return {("o1", "o1"): jnp.asarray(0.0)}


MODELS = {
    model.__name__: model
    for model in (
        straight,
        bend_euler,
        straight_heater_metal,
        ebeam_bdc_te1550,
        ebeam_terminator_te1550,
    )
}
