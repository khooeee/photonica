"""Train the digit reader. Only needed to change it: the result is saved in the project."""

import gzip
import urllib.request
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

from photonica.digit_reader.network import SAVED, Network
from photonica.digit_reader.picture import CANVAS, shrink

SOURCE = "https://storage.googleapis.com/cvdf-datasets/mnist/"
HIDDEN = 32
ROUNDS = 40
BATCH = 200
VARIATIONS = 3  # moved, tilted and resized copies of every digit
SAVED_TEST_DIGITS = 2000


def train(folder: Path) -> None:
    images, labels = _digits(folder, "train")
    test_images, test_labels = _digits(folder, "t10k")
    rng = np.random.default_rng(0)
    pictures = [shrink(images)]
    pictures += [shrink(_vary(images, rng)) for _ in range(VARIATIONS)]
    network = _fit(np.concatenate(pictures), np.tile(labels, VARIATIONS + 1), rng)

    test_pictures = shrink(test_images)
    print(f"Reads {network.accuracy(test_pictures, test_labels):.1%} of 10,000 new digits")
    chosen = rng.choice(len(test_labels), SAVED_TEST_DIGITS, replace=False)
    np.savez_compressed(
        SAVED,
        weights_1=network.weights[0].astype(np.float32),
        weights_2=network.weights[1].astype(np.float32),
        offsets_1=network.offsets[0].astype(np.float32),
        offsets_2=network.offsets[1].astype(np.float32),
        test_pictures=np.round(test_pictures[chosen] * 255).astype(np.uint8),
        test_labels=test_labels[chosen],
    )


def _digits(folder: Path, name: str) -> tuple[np.ndarray, np.ndarray]:
    folder.mkdir(parents=True, exist_ok=True)
    parts = []
    for kind, header in (("images-idx3", 16), ("labels-idx1", 8)):
        path = folder / f"{name}-{kind}-ubyte.gz"
        if not path.exists():
            with urllib.request.urlopen(SOURCE + path.name, timeout=60) as reply:
                path.write_bytes(reply.read())
        parts.append(np.frombuffer(gzip.decompress(path.read_bytes()), np.uint8, offset=header))
    return parts[0].reshape(-1, CANVAS, CANVAS) / 255, parts[1]


def _vary(images: np.ndarray, rng) -> np.ndarray:
    """Tilt, resize and move each digit a little, the way people's writing varies."""
    count = len(images)
    angle = rng.normal(0, 0.15, (count, 1, 1))
    stretch = rng.normal(1, 0.08, (2, count, 1, 1))
    move = rng.normal(0, 0.7, (2, count, 1, 1))
    middle = (CANVAS - 1) / 2
    rows, columns = np.indices((CANVAS, CANVAS)) - middle
    from_rows = (rows * np.cos(angle) - columns * np.sin(angle)) * stretch[0] + move[0] + middle
    from_columns = (rows * np.sin(angle) + columns * np.cos(angle)) * stretch[1] + move[1] + middle
    which = np.broadcast_to(np.arange(count)[:, None, None], from_rows.shape)
    return map_coordinates(images, [which, from_rows, from_columns], order=1)


def _fit(pictures: np.ndarray, labels: np.ndarray, rng) -> Network:
    """Plain Adam training of the two matrices and their offsets."""
    inputs = pictures.shape[1]
    values = [
        rng.normal(0, 0.2, (HIDDEN, inputs)),
        rng.normal(0, 0.2, (10, HIDDEN)),
        np.zeros(HIDDEN),
        np.zeros(10),
    ]
    average = [np.zeros_like(v) for v in values]
    spread = [np.zeros_like(v) for v in values]
    wanted = np.eye(10)[labels]
    step = 0
    for current in range(ROUNDS):
        speed = 0.004 * (1 - current / ROUNDS) + 0.0001
        order = rng.permutation(len(pictures))
        for start in range(0, len(order), BATCH):
            step += 1
            rows = order[start : start + BATCH]
            for i, slope in enumerate(_slopes(values, pictures[rows], wanted[rows])):
                average[i] = 0.9 * average[i] + 0.1 * slope
                spread[i] = 0.999 * spread[i] + 0.001 * slope**2
                size = np.sqrt(spread[i] / (1 - 0.999**step)) + 1e-8
                values[i] -= speed * average[i] / (1 - 0.9**step) / size
    return Network((values[0], values[1]), (values[2], values[3]))


def _slopes(values, pictures, wanted) -> list[np.ndarray]:
    network = Network((values[0], values[1]), (values[2], values[3]))
    hidden = network.hidden(pictures)
    miss = (network.confidence(pictures) - wanted) / len(pictures)
    back = (miss @ values[1]) * (hidden > 0)
    return [
        back.T @ pictures + 1e-5 * values[0],
        miss.T @ hidden + 1e-5 * values[1],
        back.sum(axis=0),
        miss.sum(axis=0),
    ]
