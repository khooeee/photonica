# Photonica

Check command: `uv run pytest`. After changing the drawing or the simulation, also run `uv run photonica build` and commit `results/`.

## Code map

All in `src/photonica/`.

- **Drawing:** `interferometer.py` (the repeated part), `flipped_splitter.py`, `optics.py` (light path), `layout.py` (adds fibre couplers, wires and pads), `design_rules.py`
- **Simulation:** `coupler_data.py` (reads kit data), `models.py` (one function per drawn part), `drawn_netlist.py` (reads the circuit from `optics.py`), `simulated_chip.py`, `light_map.py` (brightness inside the chip)
- **Programming the chip:** `tuning.py` (matrix to heater settings), `realign.py` (other laser colours)
- **Playground:** `playground.py` (local server), `playground_api.py` (what the page can ask), `chip_shapes.py` (real outlines matched to the light inside them), `web/` (the page: `chip_view.js` is the simple picture, `real_view.js` and `camera.js` the real chip)
- **Results:** `study.py`, `accuracy_picture.py`, `chip_picture.py`, `style.py`, `cli.py`

## Watch out

- The simulation follows connections, not shapes. Waveguides that cross by mistake still simulate correctly, so always run `design_rules.py` after moving anything.
- The top and bottom paths must stay the same length, or the chip only works at one colour.
- A new drawn part needs a function of the same name in `models.py`.
