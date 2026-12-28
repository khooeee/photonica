# Photonica

A chip that multiplies a 2×2 matrix by two numbers using light. This repo draws the chip and simulates it. Nothing has been manufactured yet.

## Projects

- [Playground](src/photonica/playground/) lets you tune the simulated chip and follow light through its paths.
- [How it works](src/photonica/how_it_works/) shows how light waves multiply matrices and cancel each other out.
- [Digit reader](src/photonica/digit_reader/) uses the chip to recognise handwritten numbers.

Each project has its own `web/` folder for the page, scripts and styles. [Shared](src/photonica/shared/) holds the chip design, simulator and reusable controls. One [local server](src/photonica/server.py) runs all three projects.

![The chip](results/chip.png)

## Try it

```bash
uv run photonica play                                   # play with the chip in your browser
uv run photonica multiply "0.5 -0.8; 0.3 0.9" "1 0.5"   # multiply with the simulated chip
uv run photonica build                                  # rebuild the chip file and pictures
uv run pytest                                           # run the checks
```

Start with **How it works**. Two waves add in one row and cancel in the other. Switch to **Column 2** to flip one input and move the dark output. Drag the sliders in either matrix to see how the answer changes. Each pass gives one column of the product.

The waves show the ideal arithmetic. Choose **Try these numbers in Playground** to send the highlighted column through the simulated chip. Drag the matrix, inputs, heaters and laser colour, and watch the light move. Switch to **Real chip** to zoom around the actual drawing. Make a flawed chip to see its answers go wrong, then tune it.

The **Digit reader** page puts the chip to work. Draw a number and a small AI guesses it, using the chip for all its multiplying. Replay the 592 steps one by one, let the heaters drift until it misreads, then tune it back.

`results/matrix_chip.gds` is the chip file. Open it in [KLayout](https://www.klayout.de).

## How it works

Any matrix can be split into three steps: mix, scale, mix again. The chip does each step with the same part. It splits light in two, delays one half with a tiny heater, and recombines it. Five heaters set the matrix. The two input numbers are the strengths of two light beams, and a negative number is a beam with its wave flipped.

### Reading digits

The AI looks at a drawing as 8×8 squares. Round 1 turns the 64 squares into 32 clues, and round 2 turns the clues into 10 scores. Those two matrices are cut into 592 pieces of 2×2, and the chip does them one after another. Ordinary code does the rest: adding up the pieces, and keeping only the clues above zero.

The AI is already trained. `uv run photonica train` trains it again, which downloads 60,000 handwritten digits.

## What the simulation shows

![Accuracy](results/accuracy.png)

- The simulation follows the drawing itself, so a wrong connection in the drawing gives wrong answers.
- 40 chips with random manufacturing errors were wrong at first. After tuning their heaters, all of them gave the right answers.
- The heater electronics limit accuracy. Typical error is 0.64% with 8-bit control and 0.04% with 12-bit control.
- One heater setting also works for nearby laser colours, with about 1% error at 2.5 nm away. Several colours could share one chip.
- On 2,000 test digits, the tuned chip reads 97.8%, the same as ordinary code. An untuned flawed chip only guesses. Heaters that drift by 10° bring it down to about 93%, and 30° to about half.
- A few matrices cannot be matched exactly because the splitters are not perfectly 50/50. `0 1; 0.5 0` is off by about 0.2%.

## What it leaves out

- Detector noise, laser noise, heat leaking between heaters, and stray reflections.
- Light lost entering and leaving the chip. The kit's simple model assumes about 6 dB each way.
- The laser and detector hardware. Reading negative answers needs detectors that compare the light with a reference beam.
- The spread of manufacturing errors is an assumption: 7 nm in width and 3.5 nm in thickness (standard deviation).

## Getting it made

The chip needs metal heaters and measures 1.44 × 0.73 mm. The regular [openEBL](https://siepic.ca/openebl/) runs make silicon only, in a 0.605 × 0.41 mm space. Its [2024 heater run](https://github.com/SiEPIC/openEBL-2024-07-Si-Heaters) allowed 0.44 × 0.47 mm. This drawing fits neither.

## Sources

For an experimental example of optical matrix multiplication with interferometers, see [Shen et al., Deep learning with coherent nanophotonic circuits](https://doi.org/10.1038/nphoton.2017.93).

Parts come from [ubcpdk](https://github.com/gdsfactory/ubc). Splitter data and manufacturing limits come from the [SiEPIC EBeam kit](https://github.com/SiEPIC/SiEPIC_EBeam_PDK) ([MIT licence](src/photonica/shared/data/bdc/LICENSE.md)).

The handwritten digits are [MNIST](https://en.wikipedia.org/wiki/MNIST_database), by Yann LeCun, Corinna Cortes and Christopher Burges. 2,000 of them, shrunk to 8×8, are saved in `src/photonica/digit_reader/digit_reader.npz`.

## Licence

[MIT](LICENSE). The bundled splitter data keeps its own [MIT licence](src/photonica/shared/data/bdc/LICENSE.md).
