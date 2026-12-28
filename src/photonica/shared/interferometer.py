"""One heater-tuned interferometer: the only building block on the chip."""

import gdsfactory as gf
from gdsfactory.component import Component

from photonica.shared.flipped_splitter import flipped_splitter

HEATER_LENGTH = 150.0


@gf.cell
def interferometer(two_heaters: bool = False) -> Component:
    """Split light in two, delay one arm with a heater, and recombine.

    Both arms are the same length, so the heaters alone set the result.
    With `two_heaters`, driving both arms together shifts the phase of the
    output without changing its strength.

    The splitter's two outputs have slightly different delays that vary with
    colour. The second splitter is the first one rotated, not mirrored, so the
    two differences cancel.

    Ports: o1 lower left, o2 upper left, o3 upper right, o4 lower right.
    """
    return gf.c.mzi(
        delta_length=0,
        length_x=HEATER_LENGTH,
        length_y=10,
        splitter="ebeam_bdc_te1550",
        combiner=flipped_splitter(),
        straight_x_top="straight_heater_metal",
        straight_x_bot="straight_heater_metal" if two_heaters else "straight",
        port_e1_splitter="o3",
        port_e0_splitter="o4",
        port_e1_combiner="o3",
        port_e0_combiner="o4",
    )
