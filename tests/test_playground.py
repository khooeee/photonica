import json
import re
import threading
import urllib.error
import urllib.request

import numpy as np
import pytest

from photonica.light_map import NAMES, light_map
from photonica.playground import FILES, WEB, make_server
from photonica.simulated_chip import SimulatedChip

MATRIX = [[0.5, -0.8], [0.3, 0.9]]
INPUTS = [1, 0.5]


@pytest.fixture(scope="module")
def ask():
    server = make_server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def send(path, body=None):
        data = None if body is None else json.dumps(body).encode()
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}{path}", data) as reply:
            return reply.read() if body is None else json.load(reply)

    yield send
    server.shutdown()
    server.server_close()


def run(ask, chip, program, tuned_chip=None, **changes):
    request = {
        "chip": chip,
        "tunedChip": tuned_chip or chip,
        "matrix": MATRIX,
        "inputs": INPUTS,
        "program": program,
        "phases": program["phases"],
        "wavelength": 1.55,
    }
    return ask("/api/run", {**request, **changes})


def test_flawed_chip_is_wrong_until_tuned(ask):
    perfect = ask("/api/chip", {"flawed": False})
    program = ask("/api/tune", {"chip": perfect, "matrix": MATRIX})
    result = run(ask, perfect, program)
    np.testing.assert_allclose(result["correct"], [0.1, 0.75])
    np.testing.assert_allclose(result["answer"], [0.1, 0.75], atol=1e-4)

    flawed = {"width": 508.0, "thickness": 217.0, "offsets": [1.0, 2.0, 3.0, 4.0, 5.0]}
    before = run(ask, flawed, program, tuned_chip=perfect)
    assert np.abs(np.subtract(before["matrix"], MATRIX)).max() > 0.1
    retuned = ask("/api/tune", {"chip": flawed, "matrix": MATRIX, "program": program})
    np.testing.assert_allclose(run(ask, flawed, retuned)["matrix"], MATRIX, atol=1e-4)


def test_small_matrix_changes_move_the_heaters_smoothly(ask):
    chip = ask("/api/chip", {"flawed": False})
    first = ask("/api/tune", {"chip": chip, "matrix": MATRIX})
    nudged = [[0.51, -0.8], [0.3, 0.9]]
    second = ask("/api/tune", {"chip": chip, "matrix": nudged, "program": first})
    moved = np.angle(np.exp(1j * np.subtract(first["phases"], second["phases"])))
    assert np.abs(moved).max() < 0.2


def test_answer_drifts_gradually_with_laser_colour(ask):
    chip = ask("/api/chip", {"flawed": False})
    program = ask("/api/tune", {"chip": chip, "matrix": MATRIX})
    errors = [
        np.abs(np.subtract(run(ask, chip, program, wavelength=w)["matrix"], MATRIX)).max()
        for w in (1.5505, 1.555, 1.57)
    ]
    assert errors[0] < 0.01 < errors[1] < errors[2]


def test_empty_matrix_gets_a_clear_message(ask):
    chip = ask("/api/chip", {"flawed": False})
    with pytest.raises(urllib.error.HTTPError) as problem:
        ask("/api/tune", {"chip": chip, "matrix": [[0, 0], [0, 0]]})
    assert "isn't zero" in json.load(problem.value)["error"]


def test_light_map_agrees_with_the_chip_outputs():
    rng = np.random.default_rng(3)
    chip = SimulatedChip(510, 217, rng.uniform(0, 6, 5))
    phases, sent = rng.uniform(0, 6, 5), np.array([1, 0.5j])
    light = light_map(chip, phases, sent)
    inside = np.array([light["mix_out.upper_out"], light["mix_out.lower_out"]])
    outputs = np.abs(chip.matrix(phases) @ sent) ** 2
    lost_on_the_way_out = outputs / inside
    assert lost_on_the_way_out[0] == pytest.approx(lost_on_the_way_out[1])
    assert 0.85 < lost_on_the_way_out[0] < 1


def test_real_chip_outlines_cover_every_lit_path(ask):
    shapes = ask("/api/draw", {})
    assert set(shapes["light"]) == {*NAMES, "input_1", "input_2", "unused"}
    assert all(path.startswith("M") for path in shapes["light"].values())
    assert len(shapes["heaters"]) == 5
    # Paths carrying different light must not have been joined together.
    for name in NAMES:
        if not name.startswith("mix_out.") or name.endswith("_arm"):
            assert shapes["light"][name].count("M") == 1, name


def test_walkthrough_example_moves_the_dark_output(ask):
    matrix = [[0.5, 0.5], [0.5, -0.5]]
    chip = ask("/api/chip", {"flawed": False})
    program = ask("/api/tune", {"chip": chip, "matrix": matrix})
    for column, answer, dark_port in [
        ([1, 1], [1, 0], "mix_out.lower_out"),
        ([1, -1], [0, 1], "mix_out.upper_out"),
    ]:
        result = run(ask, chip, program, matrix=matrix, inputs=column)
        np.testing.assert_allclose(result["answer"], answer, atol=1e-4)
        assert result["light"][dark_port] < 1e-8


@pytest.mark.parametrize(
    "page, app",
    [("index.html", "app.js"), ("multiply.html", "multiply.js"), ("digits.html", "digits.js")],
)
def test_page_has_everything_its_script_needs(page, app):
    html, script = (WEB / page).read_text(), (WEB / app).read_text()
    for name in re.findall(r'find\("([\w-]+)"\)', script):
        assert f'id="{name}"' in html
    for name in re.findall(r'(?:href|src)="/?([\w.]+)"', html):
        assert (WEB / name).exists()


def test_every_web_file_is_served_and_its_imports_exist(ask):
    assert {file.name for file in FILES.values()} == {file.name for file in WEB.iterdir()}
    for path, file in FILES.items():
        assert ask(path)
        for name in re.findall(r'from "\./([\w.]+)"', file.read_text()):
            assert (WEB / name).exists()


def test_simple_picture_shows_every_lit_path():
    view = (WEB / "chip_view.js").read_text()
    for name in NAMES:
        assert name.endswith("_arm") or f'"{name}"' in view
