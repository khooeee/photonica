"""How bright the light is in every stretch of waveguide on the chip."""

from functools import cache

import jax
import jax.numpy as jnp
import numpy as np
import sax

from photonica.shared.drawn_netlist import drawn_netlist
from photonica.shared.models import MODELS
from photonica.shared.simulated_chip import SimulatedChip

BLOCKS = ("mix_in", "gain_top", "gain_bottom", "mix_out")
# Inside a block: the two heated arms, then the two ways out.
PLACES = {
    "upper_arm": "sxt,o1",
    "lower_arm": "sxb,o1",
    "upper_out": "cp2__splitter,o1",
    "lower_out": "cp2__splitter,o2",
}
NAMES = tuple(f"{block}.{place}" for block in BLOCKS for place in PLACES)


def light_map(chip: SimulatedChip, phases, sent, wavelength: float = 1.55) -> dict[str, float]:
    """Brightness at each named place, for the two light waves in `sent`.

    A brightness of 1 is a full-strength input.
    """
    phases = jnp.asarray(phases) + chip.offsets
    response = _probe_function()(phases, wavelength, chip.width, chip.thickness)
    brightness = np.abs(np.asarray(response) @ np.asarray(sent)) ** 2
    return dict(zip(NAMES, brightness.tolist(), strict=True))


@cache
def _probe_function():
    probes = {
        f"{block}.{place}".replace(".", "_"): f"{block}__{port}"
        for block in BLOCKS
        for place, port in PLACES.items()
    }
    flat = {"optics": sax.flatten_netlist(drawn_netlist(), sep="__")}
    circuit, _ = sax.circuit(flat, MODELS, probes=probes)

    @jax.jit
    def solve(phases, wl, width, thickness):
        heaters = ("mix_in__sxt", "gain_top__sxt", "gain_bottom__sxt", "gain_bottom__sxb", "mix_out__sxt")
        settings = {name: {"phase": phase} for name, phase in zip(heaters, phases, strict=True)}
        result = sax.sdict(circuit(wl=wl, width=width, thickness=thickness, **settings))
        # Light only travels one way, so one of the two directions is always dark.
        return jnp.array(
            [
                [result[i, f"{name}_fwd"] + result[i, f"{name}_bwd"] for i in ("in1", "in2")]
                for name in probes
            ]
        )

    return solve
