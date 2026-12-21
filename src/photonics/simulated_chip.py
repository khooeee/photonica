"""Simulate the chip exactly as drawn: the circuit comes from the layout."""

from dataclasses import dataclass, field
from functools import cache

import jax
import jax.numpy as jnp
import numpy as np
import sax
import ubcpdk

from photonics.models import MODELS
from photonics.optics import optics

HEATERS = ("mix_in", "gain_top", "gain_bottom_upper", "gain_bottom_lower", "mix_out")

jax.config.update("jax_enable_x64", True)


@dataclass(frozen=True)
class SimulatedChip:
    """One manufactured chip.

    `width` and `thickness` are the silicon dimensions it came out with, in nm.
    `offsets` are the unknown built-in delays at each heater, in radians.
    """

    width: float = 500.0
    thickness: float = 220.0
    offsets: np.ndarray = field(default_factory=lambda: np.zeros(len(HEATERS)))

    def matrix(self, phases, wavelength: float = 1.55) -> np.ndarray:
        """The 2x2 matrix the chip applies to the light, outputs by inputs."""
        phases = jnp.asarray(phases) + self.offsets
        return np.asarray(
            transfer_function()(phases, wavelength, self.width, self.thickness)
        )


@cache
def transfer_function():
    """Compile the drawn circuit into a function of heater phases."""
    ubcpdk.PDK.activate()
    netlist = optics().get_netlist(recursive=True)
    for cell in netlist.values():
        cell["ports"] = {k: v for k, v in cell["ports"].items() if not k.startswith("e")}
    circuit, _ = sax.circuit(netlist=netlist, models=MODELS)

    @jax.jit
    def solve(phases, wl, width, thickness):
        mix_in, gain_top, gain_upper, gain_lower, mix_out = phases
        result = circuit(
            wl=wl,
            width=width,
            thickness=thickness,
            mix_in={"sxt": {"phase": mix_in}},
            gain_top={"sxt": {"phase": gain_top}},
            gain_bottom={"sxt": {"phase": gain_upper}, "sxb": {"phase": gain_lower}},
            mix_out={"sxt": {"phase": mix_out}},
        )
        result = sax.sdict(result)
        return jnp.array(
            [[result[i, o] for i in ("in1", "in2")] for o in ("out1", "out2")]
        )

    return solve
