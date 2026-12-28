"""The full chip drawing: light path, fibre couplers, heater wiring and pads."""

import gdsfactory as gf
from gdsfactory.component import Component

from photonica.shared.optics import FIBRE_X, optics

PAD_ROW = 300.0  # height of the pad rows above and below centre, µm
PAD_SIDESTEP = 115.0  # sideways room for the second pair of lower pads, µm
WIRE_WIDTH = 10.0
METAL = (12, 0)
FLOORPLAN = (99, 0)
TEXT = (10, 0)


@gf.cell
def matrix_chip() -> Component:
    chip = gf.Component()
    light = chip << optics()
    for port in light.ports:
        coupler = chip << gf.get_component("ebeam_gc_te1550")
        coupler.connect("o1", port)
        chip.add_label(port.name, position=(FIBRE_X, port.dcenter[1]), layer=TEXT)

    blocks = light.cell.insts
    for name in ("mix_in", "gain_top", "mix_out"):
        left, right = _contacts(blocks[name], upper=True)
        _wire(chip, name, left, left[0], PAD_ROW)
        _wire(chip, name, right, right[0], PAD_ROW)

    # The lower gain block has two heaters. The inner one is wired around the
    # outer one because the chip has a single wiring layer.
    left, right = _contacts(blocks["gain_bottom"], upper=False)
    _wire(chip, "gain_bottom_lower", left, left[0], -PAD_ROW)
    _wire(chip, "gain_bottom_lower", right, right[0], -PAD_ROW)
    left, right = _contacts(blocks["gain_bottom"], upper=True)
    _wire(chip, "gain_bottom_upper", left, left[0] - PAD_SIDESTEP, -PAD_ROW)
    _wire(chip, "gain_bottom_upper", right, right[0] + PAD_SIDESTEP, -PAD_ROW)

    box = chip.dbbox().enlarged(20, 20)
    chip.add_polygon(
        [(box.left, box.bottom), (box.right, box.bottom), (box.right, box.top), (box.left, box.top)],
        layer=FLOORPLAN,
    )
    return chip


def _contacts(block, upper: bool):
    """Centres of the two metal contacts of one heater, left then right."""
    ports = [p for p in block.ports if p.port_type == "electrical" and p.orientation == 90]
    heights = sorted({round(p.dcenter[1], 1) for p in ports})
    height = heights[-1] if upper else heights[0]
    chosen = [p.dcenter for p in ports if round(p.dcenter[1], 1) == height]
    return [(x, y - 5) for x, y in sorted(chosen)]


def _wire(chip, name: str, contact, pad_x: float, pad_y: float) -> None:
    """Run metal sideways from the contact, then straight to a pad."""
    x, y = contact
    half = WIRE_WIDTH / 2
    if pad_x != x:
        _rectangle(chip, min(x, pad_x) - half, y - half, max(x, pad_x) + half, y + half)
    _rectangle(chip, pad_x - half, min(y, pad_y) - half, pad_x + half, max(y, pad_y) + half)
    pad = chip << gf.get_component("pad")
    pad.dmove((pad_x, pad_y))
    chip.add_label(name, position=(pad_x, pad_y), layer=TEXT)


def _rectangle(chip, left, bottom, right, top) -> None:
    chip.add_polygon([(left, bottom), (right, bottom), (right, top), (left, top)], layer=METAL)
