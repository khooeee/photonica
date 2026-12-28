"""Turn drawings into the tiny 8x8 pictures the digit reader looks at.

This follows how the training digits were made: scale the digit to a fixed size,
then centre it by the weight of its ink.
"""

import numpy as np

SIZE = 8  # squares along each side of the final picture
CANVAS = 28  # pixels along each side of a training digit
MARGIN = 2  # training digits have an empty border, which is cut off
DIGIT_LENGTH = 17.5  # pixels along the longer side, measured at the middle of the pen line
PEN_RADIUS = 1.3  # pixels
SMALLEST_DRAWING = 0.15  # so that a dot is not blown up to full size


def shrink(images: np.ndarray) -> np.ndarray:
    """Average 28x28 images down to flat 8x8 pictures, with ink from 0 to 1."""
    inside = images[:, MARGIN:-MARGIN, MARGIN:-MARGIN]
    square = inside.shape[1] // SIZE
    blocks = inside.reshape(-1, SIZE, square, SIZE, square)
    return blocks.mean(axis=(2, 4)).reshape(-1, SIZE * SIZE)


def picture_from_strokes(strokes) -> np.ndarray:
    """`strokes` is a list of pen lines, each a list of [x, y] points from 0 to 1."""
    lines = [np.array(stroke, dtype=float).reshape(-1, 2) for stroke in strokes if len(stroke)]
    if not lines:
        return np.zeros(SIZE * SIZE)
    points = np.concatenate(lines)
    low, high = points.min(axis=0), points.max(axis=0)
    scale = DIGIT_LENGTH / max((high - low).max(), SMALLEST_DRAWING)
    middle = (CANVAS - 1) / 2
    lines = [(line - (low + high) / 2) * scale + middle for line in lines]

    image = _ink(lines)
    rows, columns = np.indices(image.shape)
    weight = np.array([(image * columns).sum(), (image * rows).sum()]) / image.sum()
    return shrink(_ink([line + middle - weight for line in lines])[None])[0]


def _ink(lines) -> np.ndarray:
    """Draw round-ended pen lines with soft edges."""
    rows, columns = np.indices((CANVAS, CANVAS))
    pixels = np.stack([columns, rows], axis=-1).reshape(-1, 1, 2)
    starts = np.concatenate([line[:-1] if len(line) > 1 else line for line in lines])
    ends = np.concatenate([line[1:] if len(line) > 1 else line for line in lines])
    along = ends - starts
    length = np.maximum((along**2).sum(axis=-1), 1e-12)
    nearest = np.clip(((pixels - starts) * along).sum(axis=-1) / length, 0, 1)
    distance = np.linalg.norm(pixels - starts - nearest[..., None] * along, axis=-1).min(axis=1)
    return np.clip(PEN_RADIUS + 0.5 - distance, 0, 1).reshape(CANVAS, CANVAS)
