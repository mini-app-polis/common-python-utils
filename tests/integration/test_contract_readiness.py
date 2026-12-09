"""The contract suite's readiness wait, against a real HTTP server.

The unit tests drive the wait with a fake probe. These put it on a real
socket: a local server that answers like a development API waking from
Railway's sleep (502s, then 200), and a port nothing listens on, so the
connection errors are the ones httpx really raises.
"""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from contract.harness import (
    READY_PATH,
    ContractConfig,
    ContractConfigError,
    wait_until_ready,
)


class _Waking(ThreadingHTTPServer):
    """Answers 502 ``unready`` times, then 200, recording each path."""

    def __init__(self, unready: int) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.unready = unready
        self.paths: list[str] = []


class _Handler(BaseHTTPRequestHandler):
    server: _Waking

    def do_GET(self) -> None:  # noqa: N802 — the http.server hook's name
        self.server.paths.append(self.path)
        if self.server.unready > 0:
            self.server.unready -= 1
            self._answer(502, b"Bad Gateway")
        else:
            self._answer(200, b'{"data": [], "meta": {}}')

    def _answer(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_: object) -> None:
        pass


@pytest.fixture
def waking() -> Iterator[_Waking]:
    server = _Waking(unready=2)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


def _config(port: int) -> ContractConfig:
    return ContractConfig(api_url=f"http://127.0.0.1:{port}", api_key="dev_abc123")


def test_waits_through_the_502s_of_a_waking_api(waking: _Waking) -> None:
    port = waking.server_address[1]

    attempts = wait_until_ready(_config(port), sleep=lambda _: None)

    assert attempts == 3
    assert waking.paths == [READY_PATH] * 3


def test_stops_on_an_api_that_never_opens_a_connection() -> None:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    # The socket is closed, so every connection to the port is refused.
    started = time.monotonic()

    with pytest.raises(ContractConfigError, match="ConnectError"):
        wait_until_ready(_config(port), deadline_seconds=1.0)

    assert 1.0 <= time.monotonic() - started < 5.0
