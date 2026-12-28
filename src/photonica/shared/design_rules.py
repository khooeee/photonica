"""Check a drawing against the kit's manufacturing limits.

Values are from the SiEPIC EBeam rule file (SiEPIC_EBeam_DRC.lydrc), in µm.
"""

import klayout.db as kdb
from gdsfactory.component import Component

TOLERANCE = 0.002
SLIVER = 25  # nm; joined pieces may overlap by rounding error at their ends
RULES = {
    "silicon": ((1, 0), 0.06, 0.07, 80),
    "heater": ((11, 0), 3.0, 3.0, 70),
    "wiring": ((12, 0), 5.0, 8.0, 70),
}


def rule_violations(chip: Component) -> dict[str, int]:
    """Count shapes that are too thin, too close together, or crossing."""
    counts = {}
    unit = chip.kcl.dbu
    for name, (layer, width, space, angle) in RULES.items():
        shapes = kdb.Region(chip.kdb_cell.begin_shapes_rec(chip.kcl.layer(*layer)))
        shapes.merge()
        limits = {
            "width": (shapes.width_check, width),
            "space": (shapes.space_check, space),
        }
        for kind, (check, limit) in limits.items():
            distance = round((limit - TOLERANCE) / unit)
            found = check(distance, False, kdb.Region.Projection, angle)
            counts[f"{name} {kind}"] = found.count()
    counts["silicon overlap"] = _overlaps(chip)
    return counts


def _overlaps(chip: Component) -> int:
    """Count places where two separately drawn waveguides lie on top of each other.

    The simulation follows connections, not shapes, so it cannot see these.
    """
    silicon = kdb.Region(chip.kdb_cell.begin_shapes_rec(chip.kcl.layer(1, 0)))
    silicon.merged_semantics = False
    return silicon.merged(2).sized(-SLIVER).count()
