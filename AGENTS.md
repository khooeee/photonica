# Photonica

Check command: `uv run pytest`. After changing the drawing or the simulation, also run `uv run photonica build` and commit `results/`.

## Code map

All in `src/photonica/`.

- **Drawing:** `interferometer.py` (the repeated part), `flipped_splitter.py`, `optics.py` (light path), `layout.py` (adds fibre couplers, wires and pads), `design_rules.py`
- **Simulation:** `coupler_data.py` (reads kit data), `models.py` (one function per drawn part), `drawn_netlist.py` (reads the circuit from `optics.py`), `simulated_chip.py`, `light_map.py` (brightness inside the chip)
- **Programming the chip:** `tuning.py` (matrix to heater settings), `realign.py` (other laser colours)
- **Playground:** `playground.py` (local server), `playground_api.py` (what the page can ask), `chip_shapes.py` (real outlines matched to the light inside them), `web/index.html` and `web/app.js` (the page), `web/chip_view.js` (simple picture), `web/real_view.js` and `web/camera.js` (real chip), `web/controls.js` (shared buttons and sliders)
- **How it works:** `web/multiply.html` and `web/multiply.js` (two matrices and a heater), `web/optical_math.js` (wave contributions and exit power), `web/wave.js` (animated waves), `web/example_from_link.js` (send one column to Playground). Check the maths with `node --test tests/multiply.test.mjs`.
- **Digit reader:** `digits/picture.py` (drawing to 8×8 squares), `digits/network.py` (the AI), `digits/train.py`, `digits/chip_network.py` (splits the AI into 2×2 steps for the chip), `digits/digit_api.py` (what the page can ask), `web/digits.html` and `web/digits.js` (the page), `web/drawing_pad.js`, `web/digit_bars.js`, `web/squares.js`, `web/replay.js` (step by step)
- **Results:** `study.py`, `accuracy_picture.py`, `chip_picture.py`, `style.py`, `cli.py`

## Watch out

- The simulation follows connections, not shapes. Waveguides that cross by mistake still simulate correctly, so always run `design_rules.py` after moving anything.
- The top and bottom paths must stay the same length, or the chip only works at one colour.
- `digits/digit_reader.npz` is made by `uv run photonica train`. Don't edit it by hand.
- A new drawn part needs a function of the same name in `models.py`.
