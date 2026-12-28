import numpy as np
import pytest

from photonica.shared.simulated_chip import HEATERS, SimulatedChip
from photonica.shared.tuning import tune

MATRICES = {
    "identity": [[1, 0], [0, 1]],
    "swap": [[0, 1], [1, 0]],
    "signs": [[1, -1], [-1, -1]],
    "one entry": [[1, 0], [0, 0]],
    "general": [[0.5, -0.8], [0.3, 0.9]],
}


@pytest.mark.parametrize("matrix", MATRICES.values(), ids=MATRICES)
def test_chip_multiplies_like_a_matrix(matrix):
    chip = SimulatedChip()
    vector = np.array([1.0, -0.5])
    answer = tune(chip, matrix).applied_matrix(chip) @ vector
    np.testing.assert_allclose(answer, np.array(matrix) @ vector, atol=1e-4)


@pytest.mark.parametrize("width", [480, 520])
@pytest.mark.parametrize("thickness", [210, 230])
def test_tuning_fixes_the_worst_manufacturing_cases(width, thickness):
    rng = np.random.default_rng(width + thickness)
    chip = SimulatedChip(width, thickness, rng.uniform(0, 2 * np.pi, len(HEATERS)))
    matrix = rng.uniform(-1, 1, (2, 2))
    np.testing.assert_allclose(tune(chip, matrix).applied_matrix(chip), matrix, atol=1e-4)


def test_chip_never_creates_light():
    chip = SimulatedChip()
    for phases in np.random.default_rng(0).uniform(0, 2 * np.pi, (200, len(HEATERS))):
        assert np.linalg.norm(chip.matrix(phases), 2) < 1


def test_light_travels_both_ways_equally_well_through_a_splitter():
    from photonica.shared.models import ebeam_bdc_te1550

    paths = ebeam_bdc_te1550()
    for start, end in (("o1", "o3"), ("o1", "o4"), ("o2", "o3"), ("o2", "o4")):
        assert paths[start, end] == paths[end, start]
        assert abs(paths[start, end]) ** 2 == pytest.approx(0.5, abs=0.02)
