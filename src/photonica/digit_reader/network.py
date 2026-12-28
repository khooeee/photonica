"""The small AI that reads digits: two rounds of multiply and add."""

from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path

import numpy as np

SAVED = Path(__file__).parent / "digit_reader.npz"


@dataclass(frozen=True)
class Network:
    """`weights` are the two matrices that the chip multiplies by.

    Everything else here is done by ordinary code.
    """

    weights: tuple[np.ndarray, np.ndarray]
    offsets: tuple[np.ndarray, np.ndarray]

    def hidden(self, pictures: np.ndarray) -> np.ndarray:
        return np.maximum(pictures @ self.weights[0].T + self.offsets[0], 0)

    def confidence(self, pictures: np.ndarray) -> np.ndarray:
        """How sure it is about each digit. Every row adds up to 1."""
        scores = self.hidden(pictures) @ self.weights[1].T + self.offsets[1]
        powers = np.exp(scores - scores.max(axis=-1, keepdims=True))
        return powers / powers.sum(axis=-1, keepdims=True)

    def accuracy(self, pictures: np.ndarray, labels: np.ndarray) -> float:
        return float(np.mean(self.confidence(pictures).argmax(axis=-1) == labels))

    def with_weights(self, weights) -> "Network":
        return replace(self, weights=tuple(weights))


@cache
def trained_network() -> Network:
    saved = np.load(SAVED)
    return Network(
        (saved["weights_1"].astype(float), saved["weights_2"].astype(float)),
        (saved["offsets_1"].astype(float), saved["offsets_2"].astype(float)),
    )


@cache
def unseen_digits() -> tuple[np.ndarray, np.ndarray]:
    """Pictures the AI never saw in training, and the right answers."""
    saved = np.load(SAVED)
    return saved["test_pictures"] / 255, saved["test_labels"]
