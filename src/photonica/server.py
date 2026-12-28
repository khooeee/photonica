"""Serve all three Photonica projects on this computer only."""

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from photonica.digit_reader.api import read_digit, replay_steps, sample_digit
from photonica.playground.api import draw_chip, run_chip, tune_chip
from photonica.shared.new_chip import new_chip

ROOT = Path(__file__).parent
KINDS = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}

# Keep the original page addresses. Scripts and styles use their project paths
# so each page can have its own app.js and style.css.
FILES = {
    "/": ROOT / "playground/web/index.html",
    "/multiply.html": ROOT / "how_it_works/web/index.html",
    "/digits.html": ROOT / "digit_reader/web/index.html",
}
FILES["/index.html"] = FILES["/"]
for asset in ROOT.glob("*/web/*"):
    if asset.is_file() and asset.suffix in (".js", ".css"):
        FILES[f"/{asset.relative_to(ROOT).as_posix()}"] = asset

ACTIONS = {
    "/api/chip": new_chip,
    "/api/draw": draw_chip,
    "/api/tune": tune_chip,
    "/api/run": run_chip,
    "/api/digits/sample": sample_digit,
    "/api/digits/read": read_digit,
    "/api/digits/steps": replay_steps,
}
PORT = 8765


class PhotonicaHandler(BaseHTTPRequestHandler):
    simulator = threading.Lock()

    def do_GET(self) -> None:
        if self.path not in FILES:
            self._reply(404, b"Not found", "text/plain")
            return
        file = FILES[self.path]
        self._reply(200, file.read_bytes(), KINDS[file.suffix])

    def do_POST(self) -> None:
        action = ACTIONS.get(self.path)
        if action is None:
            self._reply(404, b"{}", "application/json")
            return
        try:
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with self.simulator:
                status, answer = 200, action(request)
        except (KeyError, TypeError, ValueError) as problem:
            status, answer = 400, {"error": str(problem)}
        self._reply(status, json.dumps(answer).encode(), "application/json")

    def _reply(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_) -> None:
        """Keep the terminal quiet."""


def make_server(port: int = PORT) -> ThreadingHTTPServer:
    try:
        return ThreadingHTTPServer(("127.0.0.1", port), PhotonicaHandler)
    except OSError:  # the usual port is taken, so let the system pick one
        return ThreadingHTTPServer(("127.0.0.1", 0), PhotonicaHandler)


def play() -> None:
    print("Getting the simulator ready...", flush=True)
    _warm_up()
    server = make_server()
    address = f"http://127.0.0.1:{server.server_port}"
    print(f"Playground: {address}  (press Ctrl+C to stop)", flush=True)
    webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


def _warm_up() -> None:
    """The first simulation is slow because it compiles, so do it up front."""
    chip = new_chip({"flawed": False})
    request = {"chip": chip, "tunedChip": chip, "matrix": [[1, 0], [0, 0.5]]}
    program = tune_chip(request)
    settings = {"program": program, "phases": program["phases"]}
    run_chip({**request, **settings, "inputs": [1, 1], "wavelength": 1.55})
