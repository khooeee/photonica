"""Plot how close the simulated chips come to the right answers."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from photonica.shared import style
from photonica.shared.study import CHIPS, WAVELENGTHS, Study


def save_accuracy_picture(study: Study, path: Path) -> None:
    with plt.rc_context(style.FONT):
        figure, (answers, colours) = plt.subplots(1, 2, figsize=(13, 5.8), dpi=150)
        _plot_answers(answers, study)
        _plot_colours(colours, study)
        figure.tight_layout(w_pad=4)
        figure.savefig(path, facecolor="white")
        plt.close(figure)


def _plot_answers(axes, study: Study) -> None:
    style.clean(axes)
    dots = {"s": 34, "edgecolor": "white", "linewidth": 0.6}
    axes.scatter(study.exact, study.untuned, color=style.ORANGE, label="Before tuning", **dots)
    axes.scatter(study.exact, study.tuned, color=style.BLUE, label="After tuning", **dots)
    axes.set_title(f"Tuning makes {CHIPS} imperfect chips agree", loc="left", fontsize=13)
    axes.set_xlabel("Correct answer")
    axes.set_ylabel("Simulated chip's answer")
    axes.set_ylim(-1.8, 2.4)  # leaves room for the legend above the dots
    axes.set_aspect("equal", adjustable="datalim")
    axes.legend(frameon=False, loc="upper left")


def _plot_colours(axes, study: Study) -> None:
    style.clean(axes)
    shift = (WAVELENGTHS - 1.55) * 1000
    percent = study.colour_error * 100
    middle = np.median(percent, axis=0)
    high = np.percentile(percent, 90, axis=0)
    axes.fill_between(shift, middle, high, color=style.BLUE, alpha=0.18, linewidth=0)
    axes.plot(shift, middle, color=style.BLUE, linewidth=2)
    axes.text(shift[-1] + 0.8, middle[-1], "Half of\nprograms", va="center")
    axes.text(shift[-1] + 0.8, high[-1], "9 in 10\nprograms", va="center")
    axes.set_title("Nearby laser colours can share one setting", loc="left", fontsize=13)
    axes.set_xlabel("Laser colour, nm away from the one it was tuned for")
    axes.set_ylabel("Largest error, % of full scale")
    axes.set_xlim(shift[0], shift[-1])
    axes.set_ylim(0, None)
