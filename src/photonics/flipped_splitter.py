"""The kit's 50/50 splitter turned upside down."""

import gdsfactory as gf
from gdsfactory.component import Component


@gf.cell
def flipped_splitter() -> Component:
    """Ports: o1 lower left, o2 upper left, o3 upper right, o4 lower right."""
    flipped = gf.Component()
    splitter = flipped << gf.get_component("ebeam_bdc_te1550")
    splitter.name = "splitter"
    splitter.dmirror_y()
    for name, original in (("o1", "o2"), ("o2", "o1"), ("o3", "o4"), ("o4", "o3")):
        flipped.add_port(name, port=splitter.ports[original])
    return flipped
