"""Single-user loopback workbench. No uploads to third parties or persistent server state."""

from __future__ import annotations

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files

from . import __version__
from .reports import LIMIT, run_case, verify_document
from .traces import strict_loads

_ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


class Handler(BaseHTTPRequestHandler):
    server: ThreadingHTTPServer

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        # Keep case names and request data out of logs.
        pass

    def _reply(self, status, data, media="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; "
            "base-uri 'none'; form-action 'none'; img-src 'self' data:",
        )
        self.end_headers()
        self.wfile.write(body)

    def _allowed(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return (
            self.headers.get_all("Host") == [host]
            and self.headers.get_all("Origin", []) in ([], ["http://" + host])
            and self.headers.get("Sec-Fetch-Site") not in ("cross-site", "same-site")
        )

    def do_GET(self):
        if not self._allowed():
            return self._reply(403, {"error": "LOCAL_ONLY"})
        if self.path == "/api/v1/health":
            return self._reply(200, {"version": __version__})
        if self.path not in _ASSETS:
            return self._reply(404, {"error": "NOT_FOUND"})
        name, media = _ASSETS[self.path]
        self._reply(200, files("qisa").joinpath("web", name).read_bytes(), media)

    def do_POST(self):
        if not self._allowed():
            return self._reply(403, {"error": "LOCAL_ONLY"})
        if self.path not in ("/api/v1/run", "/api/v1/verify", "/api/v1/replay"):
            return self._reply(404, {"error": "NOT_FOUND"})
        if self.headers.get_content_type() != "application/json":
            return self._reply(415, {"error": "JSON_REQUIRED"})
        sizes = self.headers.get_all("Content-Length", [])
        if (
            len(sizes) != 1
            or not sizes[0].isascii()
            or not sizes[0].isdigit()
            or "Transfer-Encoding" in self.headers
        ):
            return self._reply(400, {"error": "LENGTH_REQUIRED"})
        if len(sizes[0]) > 8 or int(sizes[0]) > LIMIT:
            return self._reply(413, {"error": "TOO_LARGE"})
        try:
            payload = strict_loads(self.rfile.read(int(sizes[0])))
            if self.path.endswith("/run"):
                result = run_case(payload)
            else:
                result = verify_document(payload, self.headers.get("X-Qisa-Digest"))
                if self.path.endswith("/replay"):
                    if not result["replayed"]:
                        raise ValueError("Replay needs a full report")
                    result = run_case(payload["case"])
        except (ValueError, OverflowError, RecursionError):
            return self._reply(422, {"error": "INVALID_DOCUMENT"})
        self._reply(200, result)


def local_server(port=0):
    if not 0 <= port <= 65535:
        raise ValueError("Invalid port")
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve_local(port, open_browser):
    with local_server(port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"QISA {__version__}  {url}   [Ctrl+C to stop]", flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
