# Photonica

A chip that multiplies a 2×2 matrix by two numbers using light. This repo draws the chip and simulates it. Nothing has been manufactured yet.

![The chip](results/chip.png)

## Try it

```bash
uv run photonica play                                   # play with the chip in your browser
uv run photonica multiply "0.5 -0.8; 0.3 0.9" "1 0.5"   # multiply with the simulated chip
uv run photonica build                                  # rebuild the chip file and pictures
uv run pytest                                           # run the checks
```

In the playground, drag the matrix, inputs, heaters and laser colour, and watch the light move. Switch to **Real chip** to zoom around the actual drawing. Make a flawed chip to see its answers go wrong, then tune it.

`results/matrix_chip.gds` is the chip file. Open it in [KLayout](https://www.klayout.de).

## How it works

Any matrix can be split into three steps: mix, scale, mix again. The chip does each step with the same part. It splits light in two, delays one half with a tiny heater, and recombines it. Five heaters set the matrix. The two input numbers are the strengths of two light beams, and a negative number is a beam with its wave flipped.

## What the simulation shows

![Accuracy](results/accuracy.png)

- The simulation follows the drawing itself, so a wrong connection in the drawing gives wrong answers.
- 40 chips with random manufacturing errors were wrong at first. After tuning their heaters, all of them gave the right answers.
- The heater electronics limit accuracy. Typical error is 0.64% with 8-bit control and 0.04% with 12-bit control.
- One heater setting also works for nearby laser colours, with about 1% error at 2.5 nm away. Several colours could share one chip.
- A few matrices cannot be matched exactly because the splitters are not perfectly 50/50. `0 1; 0.5 0` is off by about 0.2%.

## What it leaves out

- Detector noise, laser noise, heat leaking between heaters, and stray reflections.
- Light lost entering and leaving the chip. The kit's simple model assumes about 6 dB each way.
- The laser and detector hardware. Reading negative answers needs detectors that compare the light with a reference beam.
- The spread of manufacturing errors is an assumption: 7 nm in width and 3.5 nm in thickness (standard deviation).

## Getting it made

The chip needs metal heaters and measures 1.44 × 0.73 mm. The regular [openEBL](https://siepic.ca/openebl/) runs make silicon only, in a 0.605 × 0.41 mm space. Its [2024 heater run](https://github.com/SiEPIC/openEBL-2024-07-Si-Heaters) allowed 0.44 × 0.47 mm. This drawing fits neither.

## Sources

Parts come from [ubcpdk](https://github.com/gdsfactory/ubc). Splitter data and manufacturing limits come from the [SiEPIC EBeam kit](https://github.com/SiEPIC/SiEPIC_EBeam_PDK) (MIT, see `src/photonica/data/bdc/LICENSE.md`).
