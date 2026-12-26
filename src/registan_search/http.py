"""Polite JSON requests: one at a time, spaced out, and patient when asked to wait."""

import time
from collections.abc import Callable

import httpx

USER_AGENT = "registan-search/0.1 (non-commercial image research) python-httpx"
MAX_WAIT_SECONDS = 60


class SourceError(Exception):
    """The source could not answer. Other sources can still run."""


class LimitReached(SourceError):
    """The source's allowance is used up. Continue from the same place later."""


class PoliteClient:
    def __init__(
        self,
        client: httpx.Client,
        pause: float = 1.0,
        attempts: int = 4,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.client, self.pause, self.attempts, self.sleep = client, pause, attempts, sleep
        self._last = float("-inf")

    def get_json(self, url: str, params: dict, headers: dict | None = None) -> dict:
        return self._get(url, params, headers, _json)

    def get_image(self, url: str) -> bytes:
        return self._get(url, None, None, _image)

    def _get(self, url: str, params: dict | None, headers: dict | None, read: Callable):
        problem = "no reply"
        for attempt in range(self.attempts):
            self.sleep(max(0.0, self.pause - (time.monotonic() - self._last)))
            wait = 5.0 * 2**attempt
            try:
                reply = self.client.get(url, params=params, headers=headers)
            except httpx.TransportError as error:
                problem = f"{type(error).__name__}: {error}"
            else:
                if reply.status_code == 429:
                    wait = _retry_after(reply, wait)
                    if wait > MAX_WAIT_SECONDS:
                        raise LimitReached(f"asked to wait {wait:.0f} seconds")
                    problem = "HTTP 429"
                elif reply.status_code >= 500:
                    wait = min(_retry_after(reply, wait), MAX_WAIT_SECONDS)
                    problem = f"HTTP {reply.status_code}"
                elif reply.status_code >= 400:
                    raise SourceError(f"HTTP {reply.status_code}: {reply.text[:200]}")
                else:
                    try:
                        return read(reply)
                    except _Busy as busy:
                        problem = str(busy)
            finally:
                self._last = time.monotonic()
            if attempt + 1 < self.attempts:
                self.sleep(wait)
        if problem == "HTTP 429":
            raise LimitReached("still limited after waiting")
        raise SourceError(f"gave up after {self.attempts} attempts: {problem}")


class _Busy(Exception):
    """A successful reply that says to try again."""


def _json(reply: httpx.Response) -> dict:
    try:
        data = reply.json()
    except ValueError as error:
        raise SourceError(f"reply is not JSON: {reply.text[:100]!r}") from error
    code = _busy_code(data)
    if code is not None:
        raise _Busy(code)
    return data


def _image(reply: httpx.Response) -> bytes:
    kind = reply.headers.get("Content-Type", "")
    if not kind.startswith("image/"):
        raise SourceError(f"reply is not an image: {kind or 'no type given'}")
    return reply.content


def _retry_after(reply: httpx.Response, default: float) -> float:
    try:
        return float(reply.headers["Retry-After"])
    except (KeyError, ValueError):
        return default


def _busy_code(data: object) -> str | None:
    """MediaWiki reports errors inside a successful reply. Return the code if worth retrying."""
    error = data.get("error") if isinstance(data, dict) else None
    if not isinstance(error, dict):
        return None
    code = str(error.get("code"))
    if code in ("maxlag", "ratelimited") or "too-busy" in code:
        return code
    raise SourceError(f"{code}: {error.get('info')}")
