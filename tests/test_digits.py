import numpy as np
import pytest
from drawn_digits import DRAWN_DIGITS

from photonica.digit_reader.api import read_digit, replay_steps
from photonica.digit_reader.chip_network import PERFECT, chip_steps, network_on_chip
from photonica.digit_reader.network import trained_network, unseen_digits

FLAWED = (508.0, 217.0, (1.0, 2.0, 3.0, 4.0, 5.0))


def as_json(key):
    return dict(zip(("width", "thickness", "offsets"), key, strict=True))


def request(chip=PERFECT, tuned_chip=PERFECT, **drawing):
    return {"chip": as_json(chip), "tunedChip": as_json(tuned_chip), **drawing}


def test_chip_makes_the_same_guesses_as_ordinary_code():
    pictures, labels = unseen_digits()
    ordinary, on_chip = trained_network(), network_on_chip(PERFECT, PERFECT)
    np.testing.assert_allclose(
        on_chip.confidence(pictures), ordinary.confidence(pictures), atol=0.02
    )
    assert on_chip.accuracy(pictures, labels) > 0.97


def test_flawed_chip_only_guesses_until_tuned():
    digits = unseen_digits()
    assert network_on_chip(FLAWED, PERFECT).accuracy(*digits) < 0.25
    assert network_on_chip(FLAWED, FLAWED).accuracy(*digits) > 0.97


@pytest.mark.parametrize("digit", DRAWN_DIGITS)
def test_reads_a_drawn_digit(digit):
    answer = read_digit(request(strokes=DRAWN_DIGITS[digit]))
    assert np.argmax(answer["confidence"]) == answer["ordinary"] == digit


def test_empty_and_broken_drawings():
    answer = read_digit(request(strokes=[]))
    assert "confidence" not in answer and answer["accuracy"] > 0.97
    assert "confidence" in read_digit(request(strokes=[[[0.5, 0.5]]]))
    with pytest.raises(ValueError, match="could not be read"):
        read_digit(request(picture=[1, 2, 3]))


def test_sample_digit_can_be_read_back(ask):
    chip = ask("/api/chip", {"flawed": False})
    sample = ask("/api/digits/sample", {})
    assert 0 <= sample["label"] <= 9
    answer = ask("/api/digits/read", {"chip": chip, "tunedChip": chip, "picture": sample["picture"]})
    assert answer["picture"] == sample["picture"]


@pytest.mark.parametrize("chip", [PERFECT, FLAWED])
def test_replayed_steps_add_up_to_the_guess(chip):
    drawing = request(chip, strokes=DRAWN_DIGITS[3])
    answer, steps = read_digit(drawing), replay_steps(drawing)
    assert len(steps) == len(chip_steps()) == 592
    network, picture = trained_network(), np.array(answer["picture"])

    totals = [np.zeros(len(offsets)) for offsets in network.offsets]
    for step in steps:
        totals[step["round"] - 1][step["row"] : step["row"] + 2] += step["answer"]
    hidden = np.maximum(totals[0] * picture.max() + network.offsets[0], 0)
    scores = totals[1] * hidden.max() + network.offsets[1]
    powers = np.exp(scores - scores.max())
    np.testing.assert_allclose(powers / powers.sum(), answer["confidence"], atol=0.03)
