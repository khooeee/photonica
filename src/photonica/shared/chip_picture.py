"""Draw the chip with its parts labelled."""

from pathlib import Path

import klayout.db as kdb
import matplotlib.pyplot as plt
from gdsfactory.component import Component
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch

from photonica.shared import style

# Waveguides are 0.5 µm wide, too thin to see at this size, so they are thickened.
LAYERS = (
    ("Metal wires and pads", (12, 0), style.METAL, 0),
    ("Light path (thickened)", (1, 0), style.BLUE, 1300),
    ("Heaters", (11, 0), style.ORANGE, 1300),
)
LABELS = (
    (130, -58, "Mix inputs"),
    (570, 112, "Scale path 1"),
    (570, -8, "Scale path 2"),
    (1010, -58, "Mix outputs"),
)
FIBRES = {"out1": "Output 1", "in1": "Input 1", "in2": "Input 2", "out2": "Output 2"}


def save_chip_picture(chip: Component, path: Path) -> None:
    with plt.rc_context(style.FONT):
        figure, axes = plt.subplots(figsize=(13, 7), dpi=150)
        for order, (_, layer, colour, grow) in enumerate(LAYERS):
            shapes = kdb.Region(chip.kdb_cell.begin_shapes_rec(chip.kcl.layer(*layer)))
            shapes = shapes.merged().sized(grow).merged()
            outlines = [
                [(p.x / 1000, p.y / 1000) for p in part.each_point_hull()]
                for shape in shapes.each()
                for part in shape.decompose_trapezoids()
                for part in [kdb.Polygon(part)]
            ]
            axes.add_collection(
                PolyCollection(outlines, facecolor=colour, edgecolor=colour, linewidth=0.2, zorder=order)
            )
        for x, y, text in LABELS:
            axes.text(x, y, text, ha="center", va="center", fontsize=12, zorder=5)
        for port in next(iter(chip.insts)).ports:
            axes.text(-225, port.dcenter[1], FIBRES[port.name], ha="right", va="center", fontsize=12)
        axes.set_xlim(-340, 1220)
        axes.set_ylim(-365, 365)
        axes.set_aspect("equal")
        axes.axis("off")
        axes.plot([1000, 1200], [-330, -330], color=style.INK, linewidth=2)
        axes.text(1100, -318, "0.2 mm", ha="center", va="bottom", color=style.MUTED)
        axes.legend(
            handles=[Patch(color=colour, label=name) for name, _, colour, _ in LAYERS],
            loc="lower left", frameon=False,
        )
        figure.savefig(path, bbox_inches="tight", facecolor="white")
        plt.close(figure)
