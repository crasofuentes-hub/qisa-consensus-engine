"""Process-local admission policy for the single-user loopback server."""

from __future__ import annotations

import base64
from collections import deque
from hmac import compare_digest
from math import ceil
import threading
import time
from typing import Callable


class Access:
    def __init__(
        self,
        user: str | None,
        password: str | None,
        per_minute: int,
        clock: Callable[[], float] = time.monotonic,
    ):
        if type(per_minute) is not int or not 1 <= per_minute <= 100000:
            raise ValueError("Invalid request limit")
        self._expected = None
        if user is not None or password is not None:
            if not user or not password or ":" in user or not user.strip() or not password.strip():
                raise ValueError("Provide both QISA_BASIC_USER and QISA_BASIC_PASSWORD")
            self._expected = b"Basic " + base64.b64encode((user + ":" + password).encode("utf8"))
        self._limit = per_minute
        self._clock = clock
        self._times: deque[float] = deque()
        self._lock = threading.Lock()

    def admit(self, headers: list[str], *, meter: bool) -> tuple[int, int]:
        with self._lock:
            now = self._clock()
            while self._times and self._times[0] <= now - 60:
                self._times.popleft()
            if len(self._times) >= self._limit:
                return 429, max(1, ceil(self._times[0] + 60 - now))
            authorized = self._expected is None or (
                len(headers) == 1 and compare_digest(headers[0].encode("utf8"), self._expected)
            )
            if meter or not authorized:
                self._times.append(now)
            return (200, 0) if authorized else (401, 0)
