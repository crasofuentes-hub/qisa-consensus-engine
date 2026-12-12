"""Single-user loopback workbench. No uploads to third parties or persistent server state."""

from __future__ import annotations

import json
import webbrowser
import os
from .access import Access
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


class LocalServer(ThreadingHTTPServer):
    access: Access


class Handler(BaseHTTPRequestHandler):
    server: LocalServer

    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args: object) -> None:
        # Keep case names and request data out of logs.
        pass

    def _reply(
        self, status: int, data: object, media: str = "application/json", *, retry: int = 0
    ) -> None:
        body = data if isinstance(data, bytes) else json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        if status == 401:
            self.send_header("WWW-Authenticate", 'Basic realm="QISA", charset="UTF-8"')
        if retry:
            self.send_header("Retry-After", str(retry))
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

    def _allowed(self) -> bool:
        host = f"127.0.0.1:{self.server.server_port}"
        return (
            self.headers.get_all("Host") == [host]
            and self.headers.get_all("Origin", []) in ([], ["http://" + host])
            and self.headers.get("Sec-Fetch-Site") not in ("cross-site", "same-site")
        )

    def _admit(self) -> bool:
        if not self._allowed():
            self._reply(403, {"error": "LOCAL_ONLY"})
            return False
        status, retry = self.server.access.admit(
            self.headers.get_all("Authorization", []),
            meter=self.command == "POST" or self.path.startswith("/api/"),
        )
        if status != 200:
            self._reply(
                status, {"error": "AUTH_REQUIRED" if status == 401 else "RATE_LIMIT"}, retry=retry
            )
            return False
        return True

    def do_GET(self) -> None:
        if not self._admit():
            return
        if self.path == "/openapi.json":
            return self._reply(200, files("qisa").joinpath("openapi.json").read_bytes())
        if self.path == "/api/v1/health":
            return self._reply(200, {"version": __version__})
        if self.path not in _ASSETS:
            return self._reply(404, {"error": "NOT_FOUND"})
        name, media = _ASSETS[self.path]
        self._reply(200, files("qisa").joinpath("web", name).read_bytes(), media)

    def do_POST(self) -> None:
        if not self._admit():
            return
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
                references = self.headers.get_all("X-Qisa-Digest", [])
                if len(references) > 1:
                    raise ValueError("Ambiguous external digest")
                result = verify_document(payload, self.headers.get("X-Qisa-Digest"))
                if self.path.endswith("/replay"):
                    if not result["replayed"]:
                        raise ValueError("Replay needs a full report")
                    result = run_case(payload["case"])
        except (ValueError, OverflowError, RecursionError):
            return self._reply(422, {"error": "INVALID_DOCUMENT"})
        self._reply(200, result)


def local_server(
    port: int = 0, *, user: str | None = None, password: str | None = None, per_minute: int = 120
) -> LocalServer:
    if not 0 <= port <= 65535:
        raise ValueError("Invalid port")
    access = Access(user, password, per_minute)
    server = LocalServer(("127.0.0.1", port), Handler)
    server.access = access
    return server


def serve_local(port: int, open_browser: bool) -> None:
    with local_server(
        port,
        user=os.environ.get("QISA_BASIC_USER"),
        password=os.environ.get("QISA_BASIC_PASSWORD"),
        per_minute=int(os.environ.get("QISA_REQUESTS_PER_MINUTE", "120")),
    ) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"QISA {__version__}  {url}   [Ctrl+C to stop]", flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
