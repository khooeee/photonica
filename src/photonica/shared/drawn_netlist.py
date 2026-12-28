"""Read the light path's parts and connections back from the drawing."""

import ubcpdk

from photonica.shared.optics import optics


def drawn_netlist() -> dict:
    """One entry per cell, with the electrical ports left out."""
    ubcpdk.PDK.activate()
    netlist = optics().get_netlist(recursive=True)
    for cell in netlist.values():
        cell["ports"] = {k: v for k, v in cell["ports"].items() if not k.startswith("e")}
        cell["connections"] = {net["p1"]: net["p2"] for net in cell.pop("nets", ())}
    return netlist
