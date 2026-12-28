import gdsfactory as gf
import pytest
import ubcpdk

from photonica.shared.design_rules import rule_violations
from photonica.shared.interferometer import interferometer
from photonica.shared.layout import matrix_chip

ubcpdk.PDK.activate()


def test_chip_meets_the_manufacturing_rules():
    violations = rule_violations(matrix_chip())
    assert violations and not any(violations.values()), violations


def test_rules_catch_crossed_waveguides():
    crossed = gf.c.mzi(
        delta_length=0,
        length_x=150,
        length_y=10,
        splitter="ebeam_bdc_te1550",
        port_e1_splitter="o3",
        port_e0_splitter="o4",
        port_e1_combiner="o4",
        port_e0_combiner="o3",
    )
    assert rule_violations(crossed)["silicon overlap"] > 0


@pytest.mark.parametrize(
    "layer, count", [((11, 0), 5), ((12, 0), 10), ((13, 0), 10)], ids=["heaters", "wires", "pads"]
)
def test_electrical_parts_are_separate(layer, count):
    import klayout.db as kdb

    chip = matrix_chip()
    shapes = kdb.Region(chip.kdb_cell.begin_shapes_rec(chip.kcl.layer(*layer)))
    assert shapes.merged().count() == count


@pytest.mark.parametrize("two_heaters", [False, True])
def test_interferometer_arms_are_equal(two_heaters):
    parts = interferometer(two_heaters=two_heaters).get_netlist()["instances"]
    lengths = {name: parts[name]["settings"]["length"] for name in parts if name.startswith("s")}
    assert lengths["sxt"] == lengths["sxb"]
    assert lengths["sytl"] + lengths["sytr"] == lengths["syl"] + lengths["sybr"]
