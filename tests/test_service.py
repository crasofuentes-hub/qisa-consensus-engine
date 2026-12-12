from http.client import HTTPConnection
import base64
import json
from pathlib import Path
from threading import Thread
from io import TextIOWrapper, BytesIO
import pytest
from qisa import __version__
from qisa.access import Access
from qisa.server import local_server
from qisa.cli import main


def test_auth_window():
    clock = [0.0]
    access = Access("user", "secret", 1, lambda: clock[0])
    assert access.admit([], meter=False) == (401, 0)
    assert access.admit([], meter=True) == (429, 60)
    clock[0] = 60
    assert access.admit(["Basic dXNlcjpzZWNyZXQ="], meter=True) == (200, 0)
    for args in [(None, "x", 2), ("a", None, 2), ("a:b", "p", 2), (None, None, 0)]:
        with pytest.raises(ValueError):
            Access(*args)


def test_loopback_auth_and_schema():
    with local_server(user="alpha", password="test-ø", per_minute=2) as server:
        thread = Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()

        def get(path, auth=True):
            c = HTTPConnection(*server.server_address, timeout=3)
            token = base64.b64encode("alpha:test-ø".encode()).decode()
            try:
                c.request("GET", path, headers={"Authorization": "Basic " + token} if auth else {})
                r = c.getresponse()
                return r.status, r.headers, json.loads(r.read())
            finally:
                c.close()

        try:
            assert get("/", False)[0] == 401
            status, headers, schema = get("/openapi.json")
            assert status == 200 and schema["info"]["version"] == __version__
            assert {k.rsplit("/", 1)[-1] for k in schema["paths"]} == {
                "run",
                "replay",
                "health",
                "verify",
            }
            assert get("/api/v1/health")[0] == 200
            status, headers, _ = get("/api/v1/health")
            assert status == 429 and int(headers["Retry-After"]) > 0
        finally:
            server.shutdown()
            thread.join(2)


def test_cli_stdin(monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.stdin", TextIOWrapper(BytesIO(Path("examples/delivery.json").read_bytes()))
    )
    assert main(["run", "-"]) == 0
    assert json.loads(capsys.readouterr().out)["result"]["value"] == 14


def test_conflicting_http_references():
    from qisa.reports import run_case

    report = run_case(json.loads(Path("examples/delivery.json").read_bytes()))
    data = json.dumps(report).encode()
    with local_server() as server:
        worker = Thread(target=server.handle_request, daemon=True)
        worker.start()
        c = HTTPConnection(*server.server_address, timeout=3)
        try:
            c.putrequest("POST", "/api/v1/verify")
            c.putheader("Content-Type", "application/json")
            c.putheader("Content-Length", str(len(data)))
            c.putheader("X-Qisa-Digest", report["digest"])
            c.putheader("X-Qisa-Digest", "0" * 64)
            c.endheaders(data)
            assert c.getresponse().status == 422
        finally:
            c.close()
            worker.join(2)
