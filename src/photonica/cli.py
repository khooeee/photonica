"""Command line: play with the simulated chip, multiply with it, or rebuild its files."""

import argparse
import warnings
from pathlib import Path

import numpy as np


def main() -> None:
    warnings.filterwarnings("ignore")
    parser = argparse.ArgumentParser(prog="photonica", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("play", help="open the playground in your browser")
    multiply = commands.add_parser("multiply", help="multiply a matrix by a vector")
    multiply.add_argument("matrix", help='two rows, for example "0.5 -0.8; 0.3 0.9"')
    multiply.add_argument("vector", help='two numbers, for example "1 0.5"')
    build = commands.add_parser("build", help="write the chip file and the pictures")
    build.add_argument("folder", type=Path, nargs="?", default=Path("results"))
    commands.add_parser("train", help="train the digit reader again")
    arguments = parser.parse_args()
    if arguments.command == "play":
        from photonica.server import play

        play()
    elif arguments.command == "multiply":
        _multiply(arguments.matrix, arguments.vector)
    elif arguments.command == "train":
        from photonica.digit_reader.train import train

        train(Path("build/mnist"))
    else:
        _build(arguments.folder)


def _multiply(matrix_text: str, vector_text: str) -> None:
    from photonica.shared.simulated_chip import HEATERS, SimulatedChip
    from photonica.shared.tuning import tune

    matrix = np.array([[float(v) for v in row.split()] for row in matrix_text.split(";")])
    vector = np.array([float(v) for v in vector_text.split()])
    if matrix.shape != (2, 2) or vector.shape != (2,) or not matrix.any():
        raise SystemExit("Give a 2x2 matrix that is not all zeros, and a vector of 2 numbers.")
    chip = SimulatedChip()
    program = tune(chip, matrix)
    for name, phase in zip(HEATERS, program.phases, strict=True):
        print(f"{name:<18} {phase:6.3f} rad")
    print("Chip answer   ", np.round(program.applied_matrix(chip) @ vector, 6) + 0.0)
    print("Exact answer  ", np.round(matrix @ vector, 6) + 0.0)


def _build(folder: Path) -> None:
    import ubcpdk

    from photonica.shared.accuracy_picture import save_accuracy_picture
    from photonica.shared.chip_picture import save_chip_picture
    from photonica.shared.design_rules import rule_violations
    from photonica.shared.layout import matrix_chip
    from photonica.shared.study import DRIVE_BITS, run_study

    ubcpdk.PDK.activate()
    folder.mkdir(parents=True, exist_ok=True)
    chip = matrix_chip()
    problems = {name: count for name, count in rule_violations(chip).items() if count}
    if problems:
        raise SystemExit(f"The drawing breaks manufacturing rules: {problems}")
    chip.write_gds(folder / "matrix_chip.gds")
    save_chip_picture(chip, folder / "chip.png")

    study = run_study()
    save_accuracy_picture(study, folder / "accuracy.png")
    print(f"Average error before tuning  {_average(study.untuned - study.exact):.2g}")
    print(f"Average error after tuning   {_average(study.tuned - study.exact):.2g}")
    for bits, errors in zip(DRIVE_BITS, study.drive_error.T, strict=True):
        print(f"Error with {bits:>2}-bit heater control  {np.median(errors):.2%}")


def _average(errors) -> float:
    return float(np.sqrt(np.mean(errors**2)))
