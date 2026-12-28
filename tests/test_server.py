import re
import urllib.error
from urllib.parse import urljoin

import pytest

from photonica.server import FILES, ROOT
from photonica.shared.light_map import NAMES


@pytest.mark.parametrize(
    "page, project",
    [
        ("/", "playground"),
        ("/index.html", "playground"),
        ("/multiply.html", "how_it_works"),
        ("/digits.html", "digit_reader"),
    ],
)
def test_each_page_loads_its_own_script_and_styles(ask, page, project):
    html = ask(page).decode()
    assert f'src="/{project}/web/app.js"' in html
    assert f'href="/{project}/web/style.css"' in html
    for link in re.findall(r'(?:src|href)="(?!data:)([^"]+)"', html):
        assert ask(urljoin(page, link))

    script = ask(f"/{project}/web/app.js").decode()
    for name in re.findall(r'find\("([\w-]+)"\)', script):
        assert f'id="{name}"' in html


def test_every_web_file_is_served_and_imports_resolve(ask):
    assert set(FILES.values()) == {
        file for file in ROOT.glob("*/web/*") if file.suffix in (".html", ".js", ".css")
    }
    for path, file in FILES.items():
        assert ask(path) == file.read_bytes()
        if file.suffix != ".js":
            continue
        for module in re.findall(r'from "([^"]+)"', file.read_text()):
            target = FILES[urljoin(path, module)]
            assert target == (file.parent / module).resolve()
            assert target.parent in (file.parent, ROOT / "shared/web")


@pytest.mark.parametrize("path", ["/playground/api.py", "/digit_reader/digit_reader.npz"])
def test_only_browser_files_are_public(ask, path):
    with pytest.raises(urllib.error.HTTPError) as problem:
        ask(path)
    assert problem.value.code == 404


def test_simple_picture_shows_every_lit_path(ask):
    view = ask("/shared/web/chip_view.js").decode()
    for name in NAMES:
        assert name.endswith("_arm") or f'"{name}"' in view
