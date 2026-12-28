# Photonica

Run `uv run pytest` and `node --test tests/multiply.test.mjs`. After changing the drawing or the simulation, also run `uv run photonica build` and commit `results/`.

## Code map

All paths start at `src/photonica/`. The command line is in `cli.py`. The local server in `server.py` connects all three pages to their APIs and serves the scripts and styles in each `web/` folder.

Each project has its own `web/index.html`, `web/app.js` and `web/style.css`.

- **Playground** in `playground/` uses `api.py` for chip requests and `chip_shapes.py` for the outlines. The real chip view lives in `web/real_view.js` and `web/camera.js`. The example from How it works arrives through `web/example_from_link.js`.
- **How it works** in `how_it_works/` runs in the browser. See `web/optical_math.js` for the matrix and heater maths, and `web/wave.js` and `web/waves.css` for animation.
- **Digit reader** in `digit_reader/` uses `api.py` for requests, `picture.py` for 8×8 inputs, `network.py` and `train.py` for the AI, and `chip_network.py` for 2×2 steps. See `web/drawing_pad.js`, `web/squares.js`, `web/digit_bars.js` and `web/replay.js` for drawing and replay.

### Shared code in `shared/`

- **Drawing** uses `interferometer.py` for the repeated part, `flipped_splitter.py`, `optics.py` for the light path, `layout.py` for fibre couplers, wires and pads, and `design_rules.py` for checks.
- **Simulation** uses `coupler_data.py` to read kit data, `models.py` for each drawn part, `drawn_netlist.py` to read the circuit from `optics.py`, `simulated_chip.py` for the chip and `light_map.py` for brightness inside it.
- **Programming** uses `tuning.py` for heater settings and `realign.py` for other laser colours.
- **Web** uses `new_chip.py` to make simulated chips, `web/chip_view.js` and `web/chip_view.css` for the simple picture, `web/controls.js` for buttons, sliders and requests, and `web/style.css` for common styles.
- **Results** use `study.py`, `accuracy_picture.py`, `chip_picture.py` and `style.py`.

## Watch out

- The simulation follows connections, not shapes. Waveguides that cross by mistake still simulate correctly, so always run `shared/design_rules.py` after moving anything.
- The top and bottom paths must stay the same length, or the chip only works at one colour.
- `digit_reader/digit_reader.npz` is made by `uv run photonica train`. Don't edit it by hand.
- A new drawn part needs a function of the same name in `shared/models.py`.
