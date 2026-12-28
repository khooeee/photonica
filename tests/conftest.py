import json
import threading
import urllib.request

import pytest

from photonica.server import make_server


@pytest.fixture(scope="session")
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
