"""The light path of the chip, between the input and output fibre couplers."""

import gdsfactory as gf
from gdsfactory.component import Component, ComponentReference

from photonica.shared.interferometer import interferometer

FIBRE_PITCH = 127.0  # spacing of a standard fibre array, µm
STAGE_PITCH = 440.0  # distance between the three stages, µm
GAIN_OFFSET = 60.0  # the two gain blocks sit this far above and below centre, µm
FIBRE_X = -170.0
CLEARANCE = 20.0  # straight run past the light dumps before the first bend, µm


@gf.cell
def optics() -> Component:
    """Mix the two inputs, scale each path, then mix again.

    Any 2x2 matrix factors into rotate, stretch, rotate. `mix_in` and `mix_out`
    are the rotations; `gain_top` and `gain_bottom` are the stretch.
    """
    chip = gf.Component()
    mix_in = _place(chip, "mix_in", interferometer(), 0, 0)
    gain_top = _place(chip, "gain_top", interferometer(), STAGE_PITCH, GAIN_OFFSET)
    gain_bottom = _place(
        chip, "gain_bottom", interferometer(two_heaters=True), STAGE_PITCH, -GAIN_OFFSET
    )
    mix_out = _place(chip, "mix_out", interferometer(), 2 * STAGE_PITCH, 0)

    fibres = {
        "out1": (1.5 * FIBRE_PITCH, mix_out.ports["o3"]),
        "in1": (0.5 * FIBRE_PITCH, mix_in.ports["o2"]),
        "in2": (-0.5 * FIBRE_PITCH, mix_in.ports["o1"]),
        "out2": (-1.5 * FIBRE_PITCH, mix_out.ports["o4"]),
    }
    for name, (y, port) in fibres.items():
        end = _place(chip, name, gf.get_component("straight", length=1), FIBRE_X, y)
        chip.add_port(name, port=end.ports["o1"])
        _connect(chip, port, end.ports["o2"])

    # The top and bottom paths mirror each other, so they stay the same length.
    # Light crosses sides inside each gain block: that path can be switched fully
    # off even when the splitters are not exactly 50/50.
    _connect(chip, mix_in.ports["o3"], gain_top.ports["o1"])
    _connect(chip, mix_in.ports["o4"], gain_bottom.ports["o2"])
    _connect(chip, gain_top.ports["o3"], mix_out.ports["o2"], CLEARANCE)
    _connect(chip, gain_bottom.ports["o4"], mix_out.ports["o1"], CLEARANCE)

    # Light that a gain block throws away ends here instead of reflecting.
    for block, names in ((gain_top, ("o2", "o4")), (gain_bottom, ("o1", "o3"))):
        for name in names:
            dump = chip << gf.get_component("ebeam_terminator_te1550")
            dump.connect("o1", block.ports[name])
    return chip


def _place(chip, name: str, spec, x: float, y: float) -> ComponentReference:
    ref = chip << gf.get_component(spec)
    ref.name = name
    ref.dmove((x, y))
    return ref


def _connect(chip, start, end, clearance: float = 0) -> None:
    gf.routing.route_single(
        chip, start, end, cross_section="strip", start_straight_length=clearance
    )
