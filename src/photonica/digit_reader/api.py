"""What the digit reader page can ask. Takes and returns plain JSON values."""

import numpy as np

from photonica.digit_reader.chip_network import (
    ChipKey,
    as_chip,
    chip_steps,
    network_on_chip,
    programs_for,
)
from photonica.digit_reader.network import trained_network, unseen_digits
from photonica.digit_reader.picture import SIZE, picture_from_strokes
from photonica.shared.light_map import light_map


def sample_digit(_: dict) -> dict:
    """A random handwritten digit the AI has never seen."""
    pictures, labels = unseen_digits()
    chosen = np.random.default_rng().integers(len(labels))
    return {"picture": pictures[chosen].tolist(), "label": int(labels[chosen])}


def read_digit(request: dict) -> dict:
    """What the chip and ordinary code each make of a drawing."""
    picture = _picture(request)
    on_chip = network_on_chip(_key(request["chip"]), _key(request["tunedChip"]))
    answer = {"picture": picture.tolist(), "accuracy": on_chip.accuracy(*unseen_digits())}
    if picture.any():
        answer["confidence"] = on_chip.confidence(picture).tolist()
        answer["ordinary"] = int(trained_network().confidence(picture).argmax())
    return answer


def replay_steps(request: dict) -> list[dict]:
    """The heaters and light for each 2x2 multiplication, in order."""
    picture = _picture(request)
    key, tuned_key = _key(request["chip"]), _key(request["tunedChip"])
    on_chip, chip = network_on_chip(key, tuned_key), as_chip(key)
    # Light can't be brighter than the laser, so each round is scaled to fit.
    rounds = [values / max(values.max(), 1e-9) for values in (picture, on_chip.hidden(picture))]

    steps = []
    for (layer, row, column), program in zip(chip_steps(), programs_for(tuned_key), strict=True):
        inputs = rounds[layer][column : column + 2]
        piece = on_chip.weights[layer][row : row + 2, column : column + 2]
        light = light_map(chip, program.phases, inputs * np.exp(1j * program.sender))
        steps.append(
            {
                "round": layer + 1,
                "row": row,
                "column": column,
                "inputs": _short(inputs),
                "answer": _short(piece @ inputs),
                "phases": _short(program.phases),
                "light": {name: round(value, 3) for name, value in light.items()},
            }
        )
    return steps


def _picture(request: dict) -> np.ndarray:
    if "strokes" in request:
        picture = picture_from_strokes(request["strokes"])
    else:
        picture = np.array(request["picture"], dtype=float)
    if picture.shape != (SIZE * SIZE,) or not np.isfinite(picture).all():
        raise ValueError("That drawing could not be read. Clear it and try again.")
    return picture


def _key(chip: dict) -> ChipKey:
    offsets = tuple(float(offset) for offset in chip["offsets"])
    return float(chip["width"]), float(chip["thickness"]), offsets


def _short(values) -> list[float]:
    return np.round(values, 3).tolist()
