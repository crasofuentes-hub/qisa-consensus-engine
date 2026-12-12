import json
import threading
from http.client import HTTPConnection
from pathlib import Path
import pytest
from qisa.cli import main
from qisa.server import local_server


@pytest.fixture
def request_local():
    with local_server() as server:
        host, port = server.server_address
        assert host == "127.0.0.1"
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()

        def send(path, body=None, **headers):
            conn = HTTPConnection(host, port, timeout=4)
            try:
                conn.request(
                    "GET" if body is None else "POST",
                    path,
                    body,
                    headers={"Content-Type": "application/json", **headers},
                )
                response = conn.getresponse()
                assert response.getheader("Cache-Control") == "no-store"
                assert "frame-ancestors 'none'" in response.getheader("Content-Security-Policy")
                payload = response.read()
                if response.getheader("Content-Type").startswith("application/json"):
                    payload = json.loads(payload)
                return response.status, payload
            finally:
                conn.close()

        try:
            yield send
        finally:
            server.shutdown()
            thread.join(2)


def test_routes(request_local):
    send = request_local
    for path in ("/", "/style.css", "/app.js"):
        status, content = send(path)
        assert status == 200 and len(content) > 1000
    assert send("/api/v1/health") == (200, {"version": "1.0.0"})
    assert send("/unknown")[0] == 404
    assert send("/unknown", b"{}")[0] == 404
    status, data = send("/api/v1/run", Path("examples/delivery.json").read_bytes())
    assert status == 200
    raw = json.dumps(data)
    assert send("/api/v1/verify", raw)[1]["valid"]
    assert send("/api/v1/replay", raw) == (200, data)
    assert send("/api/v1/replay", json.dumps(data["trace"]))[0] == 422
    assert send("/api/v1/verify", raw, **{"X-Qisa-Digest": "bad"})[0] == 422
    assert send("/api/v1/run", "{")[0] == 422


def test_boundaries(request_local):
    send = request_local
    assert send("/", Host="example.invalid")[0] == 403
    assert send("/api/v1/run", "{}", Origin="https://example.invalid")[0] == 403
    for name, value, status in [
        ("Content-Type", "text/plain", 415),
        ("Content-Length", "-3", 400),
        ("Content-Length", "2000000", 413),
        ("Sec-Fetch-Site", "cross-site", 403),
    ]:
        assert send("/api/v1/run", "{}", **{name: value})[0] == status
    assert main(["serve", "--port", "65536"]) == 2


def test_browser_flag(monkeypatch):
    called = []

    def stop(self):
        raise KeyboardInterrupt

    monkeypatch.setattr("qisa.server.webbrowser.open", called.append)
    monkeypatch.setattr("qisa.server.ThreadingHTTPServer.serve_forever", stop)
    assert main(["serve", "--open"]) == 0
    assert called[0].startswith("http://127.0.0.1:")
