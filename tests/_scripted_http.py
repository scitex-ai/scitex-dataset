#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: /home/ywatanabe/proj/scitex-dataset/tests/_scripted_http.py

"""A real HTTP server on 127.0.0.1 answering from a scripted reply queue.

Used to test the catalog fetchers' retry / redirect / failure handling
without mocks: the code under test makes genuine HTTP requests and reads
genuine status codes and headers.
"""

from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Iterator

#: (status, headers, json-body). Once the queue is empty every request gets 500.
Reply = tuple[int, dict, object]


@contextmanager
def scripted_server(replies: list[Reply], *, tls=None) -> Iterator[dict]:
    """Serve ``replies`` in order; yield ``{'url', 'hits', 'paths'}``."""
    queue = list(replies)
    state: dict = {"hits": 0, "paths": []}

    class Handler(BaseHTTPRequestHandler):
        def _answer(self):
            state["hits"] += 1
            state["paths"].append(self.path)
            status, headers, body = queue.pop(0) if queue else (500, {}, {})
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(payload)

        def do_CONNECT(self):
            # Answer HTTPS locally. Never forward the tunnel to another host.
            if tls is None:
                self.send_error(405)
                return
            self.send_response(200)
            self.end_headers()
            with tls.wrap_socket(self.connection, server_side=True) as conn:
                Handler(conn, self.client_address, self.server)

        def do_GET(self):  # noqa: N802 - http.server API
            self._answer()

        def do_POST(self):  # noqa: N802 - http.server API
            length = int(self.headers.get("Content-Length") or 0)
            self.rfile.read(length)
            self._answer()

        def log_message(self, *args):
            return None

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        state["url"] = f"http://127.0.0.1:{server.server_address[1]}"
        yield state
    finally:
        server.shutdown()
        server.server_close()


# EOF
