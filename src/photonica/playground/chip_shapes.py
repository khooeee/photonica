"""The real drawing as outlines a web page can show, grouped by the light inside them."""

from collections import defaultdict
from functools import cache

import klayout.db as kdb
import ubcpdk

from photonica.shared.layout import matrix_chip
from photonica.shared.light_map import BLOCKS
from photonica.shared.optics import optics

SILICON, HEATER, METAL = (1, 0), (11, 0), (12, 0)
SMOOTHING = 3  # nm; drops outline points too fine to see

UPPER_ARM = ("b1", "sytl", "b2", "sxt", "b3", "sytr", "b4")
LOWER_ARM = ("b5", "syl", "b6", "sxb", "b7", "sybr", "b8")
# Which light runs through the waveguide joined to each block port.
ROUTES = {("mix_in", "o2"): "input_1", ("mix_in", "o1"): "input_2"}
ROUTES |= {(block, "o3"): f"{block}.upper_out" for block in BLOCKS}
ROUTES |= {(block, "o4"): f"{block}.lower_out" for block in BLOCKS}
FIBRES = {
    "in1": "input_1",
    "in2": "input_2",
    "out1": "mix_out.upper_out",
    "out2": "mix_out.lower_out",
}
HEATERS = (
    ("mix_in", "sxt"),
    ("gain_top", "sxt"),
    ("gain_bottom", "sxt"),
    ("gain_bottom", "sxb"),
    ("mix_out", "sxt"),
)


@cache
def chip_shapes() -> dict:
    """Outlines are SVG paths in µm, with y pointing down as SVG expects."""
    ubcpdk.PDK.activate()
    chip, blocks = matrix_chip(), optics().insts
    light = _light_shapes(chip, blocks)
    heaters = [_part(blocks[block], name, HEATER) for block, name in HEATERS]
    metal = kdb.Region(chip.kdb_cell.begin_shapes_rec(chip.kcl.layer(*METAL)))
    return {
        "metal": _path(metal),
        "heaters": [{"path": _path(heater), "box": _box(heater)} for heater in heaters],
        "light": {name: _path(region) for name, region in light.items()},
        "fibres": {port.name: [port.dcenter[0], -port.dcenter[1]] for port in optics().ports},
        "parts": {
            "coupler": _box(_shapes(_fibre_coupler(chip, optics().ports["in1"]), SILICON)),
            "splitter": _box(_part(blocks["mix_in"], "cp1", SILICON)),
            "heater": _box(heaters[0]),
            "dump": _box(_shapes(_dump(blocks["gain_top"].ports["o4"]), SILICON)),
        },
    }


def _light_shapes(chip, blocks) -> dict[str, kdb.Region]:
    light = defaultdict(kdb.Region)
    for block in BLOCKS:
        for name in UPPER_ARM:
            light[f"{block}.upper_arm"] += _part(blocks[block], name, SILICON)
        for name in LOWER_ARM:
            light[f"{block}.lower_arm"] += _part(blocks[block], name, SILICON)
        # Each splitter holds two waveguides, one on each side of the centre line.
        lower, upper = (_point(blocks[block].ports[port]).y for port in ("o1", "o2"))
        for splitter, kind in (("cp1", "arm"), ("cp2", "out")):
            for guide in _part(blocks[block], splitter, SILICON).merged().each():
                side = "upper" if 2 * guide.bbox().center().y > lower + upper else "lower"
                light[f"{block}.{side}_{kind}"].insert(guide)

    # With the blocks taken out, every joined-up piece left is a single route.
    routes = kdb.Region()
    for part in optics().insts:
        if part.name not in BLOCKS:
            routes += _shapes(part, SILICON)
    for route in routes.merged().each():
        light[_route_name(route, blocks)].insert(route)

    for port in optics().ports:
        light[FIBRES[port.name]] += _shapes(_fibre_coupler(chip, port), SILICON)
    return dict(light)


def _route_name(route: kdb.Polygon, blocks) -> str:
    for (block, port), name in ROUTES.items():
        joint = _point(blocks[block].ports[port])
        nearby = kdb.Box(joint, joint).enlarged(50, 50)
        if not (kdb.Region(route) & kdb.Region(nearby)).is_empty():
            return name
    return "unused"  # the spare input of a gain block, which never sees light


def _fibre_coupler(chip, port):
    parts = (i for i in chip.insts if "gc" in i.cell.name)
    return next(i for i in parts if _point(i.ports["o1"]) == _point(port))


def _dump(port):
    parts = (i for i in optics().insts if "terminator" in i.cell.name)
    return next(i for i in parts if _point(i.ports["o1"]) == _point(port))


def _point(port) -> kdb.Point:
    """A port's position in nm, the unit the outlines use."""
    return kdb.Point(*(round(v * 1000) for v in port.dcenter))


def _part(block, name: str, layer) -> kdb.Region:
    """One named piece of a block, where it sits on the chip."""
    return _shapes(block.cell.insts[name], layer).transformed(block.cplx_trans)


def _shapes(part, layer) -> kdb.Region:
    cell = part.cell
    shapes = kdb.Region(cell.kdb_cell.begin_shapes_rec(cell.kcl.layer(*layer)))
    return shapes.transformed(part.cplx_trans)


def _path(region: kdb.Region) -> str:
    outlines = []
    for polygon in region.merged().smoothed(SMOOTHING).each():
        rings = [polygon.each_point_hull()]
        rings += [polygon.each_point_hole(i) for i in range(polygon.holes())]
        for ring in rings:
            points = " ".join(f"{p.x / 1000:g},{-p.y / 1000:g}" for p in ring)
            outlines.append(f"M{points}Z")
    return "".join(outlines)


def _box(region: kdb.Region) -> list[float]:
    """Left, top, width and height."""
    box = region.bbox()
    return [v / 1000 for v in (box.left, -box.top, box.width(), box.height())]
