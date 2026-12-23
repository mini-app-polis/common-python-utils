"""SwingStation's Upload API: publish DJ sets and read their stats.

SwingStation (swingstation.app) publishes West Coast Swing sets from public
Spotify playlists. One key (``SWINGSTATION_API_KEY``) acts as its DJ. The API
allows 60 requests an hour per key and 10 uploads per DJ a day; a replace
does not count against the daily limit.

Waits: a ``rate_limited`` answer carries ``retry_after_seconds``, and is
retried after it unless the wait is longer than ``MAX_RETRY_WAIT_SECONDS``
or would cross the run deadline, so a long limit fails fast instead of
using up a run other services share; a 503
(``geocoder_unavailable``, ``spotify_busy``) is retried after a backoff. A
``daily_limit`` is never waited out: it raises
:class:`SwingStationDailyLimit`, so a backfill stops for the day.
"""

from __future__ import annotations

import datetime as dt
import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx

from mini_app_polis import logger as logger_mod
from mini_app_polis.deadline import _ensure_time_left, _wait_crosses_deadline

log = logger_mod.get_logger()

#: The longest wait one retry sleeps. A longer one ends the retries, as a
#: wait past the run deadline does.
MAX_RETRY_WAIT_SECONDS: float = 10

SWINGSTATION_API_URL = "https://www.swingstation.app/api/v1"

#: Seconds one request may take; a run deadline is the other bound.
SWINGSTATION_REQUEST_TIMEOUT_SECONDS: float = 30

#: Uploads a DJ may make in 24 hours; a replace does not count.
DAILY_UPLOAD_LIMIT = 10

API_KEY_ENV = "SWINGSTATION_API_KEY"

_MAX_ATTEMPTS = 3


class SwingStationError(RuntimeError):
    """SwingStation refused a request: its error ``code``, the HTTP status
    and the ``details`` it gave."""

    def __init__(
        self, status: int, code: str, message: str, details: dict[str, Any]
    ) -> None:
        super().__init__(f"SwingStation {status} {code}: {message}")
        self.status = status
        self.code = code
        self.details = details


class SwingStationDailyLimit(SwingStationError):
    """The DJ's 10 uploads a day are used; ``retry_at`` says when more are."""

    @property
    def retry_at(self) -> dt.datetime | None:
        """When SwingStation takes uploads again, or None if it did not say."""
        return _timestamp(self.details.get("retry_at"))


@dataclass(frozen=True)
class SwingStationEvent:
    """An event as SwingStation lists it."""

    id: str
    name: str
    type: str
    city: str
    country: str


@dataclass(frozen=True)
class NewEvent:
    """An event SwingStation does not have yet, created with the upload."""

    name: str
    city: str
    country: str = "US"
    type: str = "local event"


@dataclass(frozen=True)
class SocialSet:
    """One social set to publish: its playlist, event, day and start time."""

    spotify_url: str
    date: dt.date
    start_time: dt.time
    event_id: str | None = None
    new_event: NewEvent | None = None
    name: str | None = None
    co_djs: tuple[str, ...] = ()

    def body(self, *, replace: bool) -> dict[str, Any]:
        """The set as SwingStation's upload endpoint takes it, replacing an
        upload of the same set when ``replace`` is true."""
        if (self.event_id is None) == (self.new_event is None):
            raise ValueError("a set needs exactly one of event_id and new_event")
        out: dict[str, Any] = {
            "spotify_url": self.spotify_url,
            "date": self.date.isoformat(),
            "start_time": self.start_time.strftime("%H:%M"),
        }
        if self.event_id is not None:
            out["event_id"] = self.event_id
        if self.new_event is not None:
            out["new_event"] = {
                "name": self.new_event.name,
                "type": self.new_event.type,
                "city": self.new_event.city,
                "country": self.new_event.country,
            }
        if self.name:
            out["name"] = self.name
        if self.co_djs:
            out["co_djs"] = list(self.co_djs)
        if replace:
            out["replace"] = True
        return out


@dataclass(frozen=True)
class PublishedSet:
    """A set SwingStation published (or would, on a dry run)."""

    id: str | None
    url: str | None
    track_count: int | None
    action: str | None = None


@dataclass(frozen=True)
class UploadResult:
    """What an upload did: the event used, the sets and any skipped tracks."""

    event_id: str | None
    event_new: bool
    sets: list[PublishedSet]
    skipped: list[dict[str, Any]] = field(default_factory=list)
    dry_run: bool = False
    #: The upload was refused as ``already_uploaded``: ``sets`` are the
    #: existing ones, and nothing changed.
    already_uploaded: bool = False


def missing_swingstation_key() -> list[str]:
    """``[API_KEY_ENV]`` when the key is unset or empty, else ``[]``."""
    return [] if (os.environ.get(API_KEY_ENV) or "").strip() else [API_KEY_ENV]


class SwingStationAPI:
    """The SwingStation calls the fleet makes, on httpx."""

    def __init__(self, api_key: str, *, http: httpx.Client | None = None) -> None:
        self._api_key = api_key
        self._http = http or httpx.Client(timeout=SWINGSTATION_REQUEST_TIMEOUT_SECONDS)

    @classmethod
    def from_env(cls) -> SwingStationAPI | None:
        """A client from ``SWINGSTATION_API_KEY``; None, with a warning, when
        it is unset, so the caller skips SwingStation."""
        if missing_swingstation_key():
            log.warning("SwingStation API key not set: skipping SwingStation.")
            return None
        return cls(os.environ[API_KEY_ENV].strip())

    # --- Reads ----------------------------------------------------------

    def events(self) -> list[SwingStationEvent]:
        """Every event SwingStation lists."""
        body = self._request("GET", "/events", context="listing SwingStation events")
        return [
            SwingStationEvent(
                id=str(e.get("id") or ""),
                name=str(e.get("name") or ""),
                type=str(e.get("type") or ""),
                city=str(e.get("city") or ""),
                country=str(e.get("country") or ""),
            )
            for e in body.get("events") or []
            if e.get("id")
        ]

    def find_event(self, name: str) -> SwingStationEvent | None:
        """The event named ``name`` (ignoring case and surrounding space)."""
        wanted = name.strip().casefold()
        return next(
            (e for e in self.events() if e.name.strip().casefold() == wanted), None
        )

    def stats(
        self,
        *,
        date_from: dt.date | None = None,
        date_to: dt.date | None = None,
        set_id: str | None = None,
    ) -> dict[str, Any]:
        """``GET /stats`` as SwingStation answers it: totals, sets, daily
        numbers, top songs and audience."""
        params: dict[str, str] = {}
        if date_from:
            params["from"] = date_from.isoformat()
        if date_to:
            params["to"] = date_to.isoformat()
        if set_id:
            params["set_id"] = set_id
        return self._request(
            "GET", "/stats", params=params, context="reading SwingStation stats"
        )

    # --- Uploads --------------------------------------------------------

    def publish_social(
        self, social: SocialSet, *, replace: bool = False, dry_run: bool = False
    ) -> UploadResult:
        """Publish one social set; ``replace`` updates the sets already
        published from its playlist, keeping their likes and plays.

        An ``already_uploaded`` refusal is not an error: the result carries
        the existing sets, with ``already_uploaded`` set.
        """
        try:
            body = self._request(
                "POST",
                "/sets",
                params={"dry_run": "true"} if dry_run else None,
                json=social.body(replace=replace),
                context="publishing a set to SwingStation",
            )
        except SwingStationError as exc:
            if exc.code != "already_uploaded":
                raise
            return UploadResult(
                event_id=None,
                event_new=False,
                sets=_sets(exc.details.get("sets") or exc.details.get("existing")),
                already_uploaded=True,
            )
        event = body.get("event") or {}
        return UploadResult(
            event_id=str(event["id"]) if event.get("id") else None,
            event_new=bool(event.get("new")),
            sets=_sets(body.get("sets")),
            skipped=list(body.get("skipped") or []),
            dry_run=dry_run,
        )

    # --- Requests -------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        context: str,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        response = self._send(
            lambda: self._http.request(
                method,
                f"{SWINGSTATION_API_URL}{path}",
                params=params,
                json=json,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Accept": "application/json",
                },
            ),
            context=context,
        )
        if response.status_code >= 400:
            raise _error(response)
        document: dict[str, Any] = response.json() if response.content else {}
        return document

    def _send(
        self, request: Callable[[], httpx.Response], *, context: str
    ) -> httpx.Response:
        """Send, retrying ``rate_limited`` after its wait and 503s and
        timeouts after a backoff, never past a run deadline."""
        last_error: BaseException | None = None
        response: httpx.Response | None = None
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            _ensure_time_left(context, last_error)
            try:
                response = request()
            except httpx.TimeoutException as exc:
                last_error = exc
                wait = float(2**attempt)
                if attempt < _MAX_ATTEMPTS and _may_wait(wait):
                    time.sleep(wait)
                    continue
                raise
            wait_for = _retry_wait(response, attempt)
            if wait_for is None:
                return response
            if attempt < _MAX_ATTEMPTS and _may_wait(wait_for):
                log.warning(
                    "SwingStation answered %d while %s (attempt %d/%d); waiting %.0fs",
                    response.status_code,
                    context,
                    attempt,
                    _MAX_ATTEMPTS,
                    wait_for,
                )
                time.sleep(wait_for)
                continue
            return response
        assert response is not None  # the loop returns or raises otherwise
        return response


def _may_wait(wait: float) -> bool:
    """Whether a retry may sleep ``wait`` seconds: short, and inside the deadline."""
    return wait <= MAX_RETRY_WAIT_SECONDS and not _wait_crosses_deadline(wait)


def _error_body(response: httpx.Response) -> dict[str, Any]:
    try:
        error = response.json().get("error")
    except (ValueError, AttributeError):
        return {}
    return error if isinstance(error, dict) else {}


def _retry_wait(response: httpx.Response, attempt: int) -> float | None:
    """Seconds to wait before retrying, or None when the answer is final."""
    if response.status_code == 503:
        return float(2**attempt)
    if response.status_code != 429:
        return None
    error = _error_body(response)
    if error.get("code") != "rate_limited":
        return None  # daily_limit: not waited out
    try:
        return max(float((error.get("details") or {})["retry_after_seconds"]), 1.0)
    except (KeyError, TypeError, ValueError):
        return None  # no usable retry_after_seconds: not retried


def _error(response: httpx.Response) -> SwingStationError:
    error = _error_body(response)
    code = str(error.get("code") or "unknown")
    details = error.get("details") if isinstance(error.get("details"), dict) else {}
    cls = SwingStationDailyLimit if code == "daily_limit" else SwingStationError
    return cls(
        response.status_code, code, str(error.get("message") or ""), details or {}
    )


def _sets(raw: Any) -> list[PublishedSet]:
    return [
        PublishedSet(
            id=str(s["id"]) if s.get("id") else None,
            url=s.get("url"),
            track_count=s.get("track_count"),
            action=s.get("action"),
        )
        for s in raw or []
        if isinstance(s, dict)
    ]


def _timestamp(value: Any) -> dt.datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
