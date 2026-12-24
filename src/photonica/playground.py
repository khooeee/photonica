"""Serve the playground page on this computer only."""

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from photonica.playground_api import draw_chip, new_chip, run_chip, tune_chip

WEB = Path(__file__).parent / "web"
FILES = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/chip_view.js": ("chip_view.js", "text/javascript"),
    "/real_view.js": ("real_view.js", "text/javascript"),
    "/camera.js": ("camera.js", "text/javascript"),
    "/svg.js": ("svg.js", "text/javascript"),
}
ACTIONS = {
    "/api/chip": new_chip,
    "/api/draw": draw_chip,
    "/api/tune": tune_chip,
    "/api/run": run_chip,
}
PORT = 8765


class PlaygroundHandler(BaseHTTPRequestHandler):
    simulator = threading.Lock()

    def do_GET(self) -> None:
        if self.path not in FILES:
            self._reply(404, b"Not found", "text/plain")
            return
        name, kind = FILES[self.path]
        self._reply(200, (WEB / name).read_bytes(), kind)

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
        return ThreadingHTTPServer(("127.0.0.1", port), PlaygroundHandler)
    except OSError:  # the usual port is taken, so let the system pick one
        return ThreadingHTTPServer(("127.0.0.1", 0), PlaygroundHandler)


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
