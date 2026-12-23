"""TIDAL through its official API v2 (openapi.tidal.com/v2, JSON:API).

Two tokens, as TIDAL hands them out (auth.tidal.com):

- **Client credentials** (``TIDAL_CLIENT_ID``, ``TIDAL_CLIENT_SECRET``):
  catalog reads, such as track search. Needs no user.
- **The owner's refresh token** (``TIDAL_REFRESH_TOKEN``): everything that
  writes to the owner's playlists, and finding one by name. TIDAL accepts
  playlist writes only with a user's token (Authorization Code with PKCE,
  scope ``playlists.write``), so a client without one can search but not
  publish. The token comes from a one-time sign-in through the API.

A refused refresh token (``invalid_grant``) raises :class:`TidalTokenExpired`
and is not retried, as Spotify's does. Every request is bounded by
``TIDAL_REQUEST_TIMEOUT_SECONDS`` and paced at least
``TIDAL_MIN_REQUEST_INTERVAL_SECONDS`` after the one before, so a run of
reads and writes stays under TIDAL's rate limit rather than leaning on
retries; 429s still honour ``Retry-After`` and 5xx and timeouts are retried,
inside any run deadline (:mod:`mini_app_polis.deadline`). A wait longer than
``MAX_RETRY_WAIT_SECONDS`` is not slept: the answer goes back to the caller
at once, so one service's rate limit cannot use up a run that others share.
"""

from __future__ import annotations

import datetime as dt
import os
import re
import time
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

import httpx

from mini_app_polis import logger as logger_mod
from mini_app_polis.deadline import _ensure_time_left, _wait_crosses_deadline

log = logger_mod.get_logger()

TIDAL_API_URL = "https://openapi.tidal.com/v2"
TIDAL_TOKEN_URL = "https://auth.tidal.com/v1/oauth2/token"
TIDAL_PLAYLIST_URL = "https://tidal.com/playlist/"

#: Per-request HTTP timeout (seconds) for every TIDAL call, token requests
#: included.
TIDAL_REQUEST_TIMEOUT_SECONDS: float = 10

#: The least time (seconds) between the starts of two TIDAL requests from
#: one client, retries included. TIDAL answers 429 to a few requests in
#: quick succession; spacing them avoids that.
TIDAL_MIN_REQUEST_INTERVAL_SECONDS: float = 0.5

#: The longest wait one retry sleeps (``Retry-After`` or backoff). A longer
#: one ends the retries, as a wait past the run deadline does.
MAX_RETRY_WAIT_SECONDS: float = 10

#: The country catalog searches and playlist reads use, unless
#: ``TIDAL_COUNTRY_CODE`` says otherwise.
DEFAULT_COUNTRY_CODE = "US"

#: TIDAL takes at most this many items in one add or remove.
ITEMS_PER_REQUEST = 50

#: The scopes the owner's token is asked for when it is refreshed.
USER_SCOPES = ("playlists.read", "playlists.write", "search.read", "user.read")

JSON_API = "application/vnd.api+json"

#: Seconds before a token's stated expiry that it is renewed anyway.
_EXPIRY_MARGIN_SECONDS = 60

_MAX_ATTEMPTS = 3

_DURATION = re.compile(
    r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?$"
)


class TidalTokenExpired(RuntimeError):
    """TIDAL refused the owner's refresh token (``invalid_grant``): it was
    revoked or replaced, and the sign-in has to be done again."""


class TidalUserTokenRequired(RuntimeError):
    """A call that acts on the owner's playlists was made without
    ``TIDAL_REFRESH_TOKEN``."""


@dataclass(frozen=True)
class TidalTrack:
    """A track as a search returns it."""

    id: str
    title: str
    version: str | None
    duration_seconds: float | None
    isrc: str | None
    #: The names of the artists it is credited to, in TIDAL's order.
    artists: tuple[str, ...] = ()


@dataclass(frozen=True)
class TidalPlaylist:
    """One of the owner's playlists, with what a snapshot of it records."""

    id: str
    name: str
    public: bool = True
    tracks_total: int = 0
    last_modified_at: dt.datetime | None = None
    description: str = ""

    @property
    def url(self) -> str:
        """The playlist's page on tidal.com."""
        return f"{TIDAL_PLAYLIST_URL}{self.id}"


@dataclass(frozen=True)
class TidalPlaylistItem:
    """One entry of a playlist: the track, and the entry's own id, which a
    removal names."""

    track_id: str
    item_id: str


def _search_track_refs(data: Any) -> list[dict[str, Any]]:
    """The track references of a search result: its ``tracks``
    relationship, whether TIDAL answers with the result or a list of one."""
    results = data if isinstance(data, list) else [data] if data else []
    refs: list[dict[str, Any]] = []
    for result in results:
        if not isinstance(result, dict):
            continue
        tracks = ((result.get("relationships") or {}).get("tracks") or {}).get(
            "data"
        ) or []
        refs.extend(
            ref
            for ref in tracks
            if isinstance(ref, dict) and ref.get("type") == "tracks"
        )
    return refs


def duration_seconds(value: str | None) -> float | None:
    """Seconds in an ISO 8601 duration (``PT2M58S``), or None when there is
    none or it cannot be read."""
    match = _DURATION.match(value or "")
    if not value or not match or not any(match.groups()):
        return None
    days, hours, minutes, seconds = (float(g) if g else 0.0 for g in match.groups())
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def missing_tidal_credentials() -> list[str]:
    """The client credentials that are unset or empty."""
    return [
        name
        for name in ("TIDAL_CLIENT_ID", "TIDAL_CLIENT_SECRET")
        if not (os.environ.get(name) or "").strip()
    ]


@dataclass
class _Token:
    value: str
    expires_at: float

    def fresh(self) -> bool:
        return time.monotonic() < self.expires_at - _EXPIRY_MARGIN_SECONDS


class TidalAPI:
    """Single entry point for TIDAL operations, as ``SpotifyAPI`` is for
    Spotify's."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        *,
        refresh_token: str | None = None,
        country_code: str = DEFAULT_COUNTRY_CODE,
        http: httpx.Client | None = None,
        min_interval: float = TIDAL_MIN_REQUEST_INTERVAL_SECONDS,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._refresh_token = refresh_token or None
        self.country_code = country_code
        self._http = http or httpx.Client(timeout=TIDAL_REQUEST_TIMEOUT_SECONDS)
        self._app_token: _Token | None = None
        self._user_token: _Token | None = None
        self._min_interval = max(min_interval, 0.0)
        self._last_request: float | None = None

    @classmethod
    def from_env(cls) -> TidalAPI | None:
        """A client from ``TIDAL_CLIENT_ID``, ``TIDAL_CLIENT_SECRET`` and,
        when set, ``TIDAL_REFRESH_TOKEN`` and ``TIDAL_COUNTRY_CODE``. None,
        with a warning, when the client credentials are missing: the caller
        skips TIDAL, as it skips Spotify without its credentials."""
        missing = missing_tidal_credentials()
        if missing:
            log.warning(
                "TIDAL credentials incomplete (%s not set): skipping TIDAL.",
                ", ".join(missing),
            )
            return None
        return cls(
            os.environ["TIDAL_CLIENT_ID"].strip(),
            os.environ["TIDAL_CLIENT_SECRET"].strip(),
            refresh_token=(os.environ.get("TIDAL_REFRESH_TOKEN") or "").strip() or None,
            country_code=(os.environ.get("TIDAL_COUNTRY_CODE") or "").strip()
            or DEFAULT_COUNTRY_CODE,
        )

    @property
    def can_write(self) -> bool:
        """Whether this client holds the owner's token, which playlist
        writes need."""
        return self._refresh_token is not None

    # --- Tokens -------------------------------------------------------------

    def _token_request(self, form: dict[str, str], context: str) -> dict[str, Any]:
        response = self._send(
            lambda: self._http.post(TIDAL_TOKEN_URL, data=form), context=context
        )
        if response.status_code in (400, 401) and _is_invalid_grant(response):
            raise TidalTokenExpired(
                "TIDAL refused the refresh token: sign in to TIDAL again through the API."
            )
        response.raise_for_status()
        body: dict[str, Any] = response.json()
        return body

    def _app_access_token(self) -> str:
        if self._app_token is None or not self._app_token.fresh():
            body = self._token_request(
                {
                    "grant_type": "client_credentials",
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                },
                "getting a TIDAL app token",
            )
            self._app_token = _token(body)
        return self._app_token.value

    def _user_access_token(self) -> str:
        if self._refresh_token is None:
            raise TidalUserTokenRequired(
                "TIDAL_REFRESH_TOKEN is not set: playlist writes need the owner's sign-in."
            )
        if self._user_token is None or not self._user_token.fresh():
            body = self._token_request(
                {
                    "grant_type": "refresh_token",
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "refresh_token": self._refresh_token,
                    "scope": " ".join(USER_SCOPES),
                },
                "refreshing the TIDAL user token",
            )
            self._user_token = _token(body)
        return self._user_token.value

    # --- Requests -----------------------------------------------------------

    def _pace(self) -> None:
        """Wait until the minimum interval since the last request has passed."""
        now = time.monotonic()
        if self._last_request is not None:
            wait = self._last_request + self._min_interval - now
            if wait > 0:
                time.sleep(wait)
                now = time.monotonic()
        self._last_request = now

    def _send(self, request: Any, *, context: str) -> httpx.Response:
        """Send with retries: 429 after its Retry-After, 5xx and timeouts
        after a backoff, never past a run deadline. Every attempt is paced
        (:meth:`_pace`)."""
        last_error: BaseException | None = None
        try:
            for attempt in range(1, _MAX_ATTEMPTS + 1):
                _ensure_time_left(context, last_error)
                if self._min_interval:
                    self._pace()
                try:
                    response: httpx.Response = request()
                except httpx.TimeoutException as exc:
                    last_error = exc
                    wait = _backoff_seconds(attempt)
                    if attempt < _MAX_ATTEMPTS and _may_wait(wait):
                        log.warning(
                            "TIDAL timeout while %s (attempt %d/%d)",
                            context,
                            attempt,
                            _MAX_ATTEMPTS,
                        )
                        time.sleep(wait)
                        continue
                    raise
                if response.status_code == 429 or response.status_code >= 500:
                    wait = (
                        _retry_after(response)
                        if response.status_code == 429
                        else _backoff_seconds(attempt)
                    )
                    if attempt < _MAX_ATTEMPTS and _may_wait(wait):
                        log.warning(
                            "TIDAL answered %d while %s (attempt %d/%d)",
                            response.status_code,
                            context,
                            attempt,
                            _MAX_ATTEMPTS,
                        )
                        time.sleep(wait)
                        continue
                return response
            raise AssertionError("unreachable")  # pragma: no cover
        finally:
            last_error = None

    def _api(
        self,
        method: str,
        path: str,
        *,
        user: bool,
        context: str,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = path if path.startswith("http") else f"{TIDAL_API_URL}{path}"
        token = self._user_access_token() if user else self._app_access_token()
        headers = {"Authorization": f"Bearer {token}", "Accept": JSON_API}
        if body is not None:
            headers["Content-Type"] = JSON_API
        response = self._send(
            lambda: self._http.request(
                method, url, params=params, json=body, headers=headers
            ),
            context=context,
        )
        response.raise_for_status()
        if not response.content:
            return {}
        document: dict[str, Any] = response.json()
        return document

    def _pages(
        self, path: str, *, user: bool, context: str, params: dict[str, Any]
    ) -> Iterator[dict[str, Any]]:
        """Each page of a JSON:API collection, following ``links.next``."""
        document = self._api("GET", path, user=user, context=context, params=params)
        while True:
            yield document
            next_link = (document.get("links") or {}).get("next")
            if not next_link:
                return
            document = self._api(
                "GET",
                urljoin(f"{TIDAL_API_URL}/", next_link.lstrip("/")),
                user=user,
                context=context,
            )

    # --- Public facade methods ------------------------------------------------

    def search_tracks(self, query: str) -> list[TidalTrack]:
        """The first page of tracks TIDAL finds for ``query``, best first.

        TIDAL takes the query as ``filter[query]`` on ``/searchResults``; the
        older form, the query as the path's resource id, is refused as an
        invalid resource ID. The tracks are the search result's ``tracks``
        relationship, in TIDAL's order, with their attributes in
        ``included``, and the artists each is credited to beside them.
        """
        if not query.strip():
            return []
        document = self._api(
            "GET",
            "/searchResults",
            user=False,
            context="searching TIDAL",
            params={
                "filter[query]": query.strip(),
                "countryCode": self.country_code,
                "include": "tracks,tracks.artists",
            },
        )
        included: dict[str, dict[str, Any]] = {}
        artist_names: dict[str, str] = {}
        for item in document.get("included") or []:
            if item.get("type") == "tracks":
                included[str(item["id"])] = item
            elif item.get("type") == "artists":
                name = str((item.get("attributes") or {}).get("name") or "")
                artist_names[str(item["id"])] = name
        tracks: list[TidalTrack] = []
        for ref in _search_track_refs(document.get("data")):
            item = included.get(str(ref.get("id")), {})
            attributes = item.get("attributes") or {}
            credited = (item.get("relationships") or {}).get("artists") or {}
            tracks.append(
                TidalTrack(
                    id=str(ref["id"]),
                    title=str(attributes.get("title") or ""),
                    version=attributes.get("version") or None,
                    duration_seconds=duration_seconds(attributes.get("duration")),
                    isrc=attributes.get("isrc") or None,
                    artists=tuple(
                        name
                        for artist in credited.get("data") or []
                        if (name := artist_names.get(str(artist.get("id")), ""))
                    ),
                )
            )
        return tracks

    def create_playlist(
        self, name: str, description: str, *, public: bool = True
    ) -> str:
        """Create one of the owner's playlists; its id."""
        document = self._api(
            "POST",
            "/playlists",
            user=True,
            context="creating a TIDAL playlist",
            body={
                "data": {
                    "type": "playlists",
                    "attributes": {
                        "name": name,
                        "description": description,
                        "accessType": "PUBLIC" if public else "UNLISTED",
                    },
                }
            },
        )
        return str(document["data"]["id"])

    def update_playlist_description(self, playlist_id: str, description: str) -> None:
        """Set a playlist's description. Raises if TIDAL refuses."""
        self._api(
            "PATCH",
            f"/playlists/{playlist_id}",
            user=True,
            context="updating the description of a TIDAL playlist",
            body={
                "data": {
                    "id": playlist_id,
                    "type": "playlists",
                    "attributes": {"description": description},
                }
            },
        )

    def get_playlist(self, playlist_id: str) -> TidalPlaylist:
        """One of the owner's playlists, as TIDAL holds it now."""
        document = self._api(
            "GET",
            f"/playlists/{playlist_id}",
            user=True,
            context="reading a TIDAL playlist",
            params={"countryCode": self.country_code},
        )
        return _playlist(document["data"])

    def user_id(self) -> str:
        """The TIDAL user id of the account the refresh token signs in as."""
        document = self._api(
            "GET", "/users/me", user=True, context="reading the owner's TIDAL user"
        )
        return str(document["data"]["id"])

    def owned_playlists(self) -> list[TidalPlaylist]:
        """Every playlist the owner's account owns, as TIDAL lists them."""
        playlists: list[TidalPlaylist] = []
        for page in self._pages(
            "/playlists",
            user=True,
            context="listing the owner's TIDAL playlists",
            params={"filter[owners.id]": "me", "countryCode": self.country_code},
        ):
            playlists.extend(_playlist(item) for item in page.get("data") or [])
        return playlists

    def find_playlist_by_name(self, name: str) -> TidalPlaylist | None:
        """The owner's playlist named exactly ``name``, if there is one."""
        return next((p for p in self.owned_playlists() if p.name == name), None)

    def playlist_items(self, playlist_id: str) -> list[TidalPlaylistItem]:
        """Every track on a playlist, in order, with its entry id."""
        items: list[TidalPlaylistItem] = []
        for page in self._pages(
            f"/playlists/{playlist_id}/relationships/items",
            user=True,
            context="reading a TIDAL playlist",
            params={"countryCode": self.country_code},
        ):
            for ref in page.get("data") or []:
                if ref.get("type") != "tracks":
                    continue
                item_id = (ref.get("meta") or {}).get("itemId")
                if item_id:
                    items.append(
                        TidalPlaylistItem(track_id=str(ref["id"]), item_id=str(item_id))
                    )
        return items

    def add_tracks(self, playlist_id: str, track_ids: list[str]) -> None:
        """Append tracks to a playlist, in order, in batches TIDAL accepts."""
        for start in range(0, len(track_ids), ITEMS_PER_REQUEST):
            batch = track_ids[start : start + ITEMS_PER_REQUEST]
            self._api(
                "POST",
                f"/playlists/{playlist_id}/relationships/items",
                user=True,
                context="adding tracks to a TIDAL playlist",
                body={
                    "data": [{"id": track_id, "type": "tracks"} for track_id in batch]
                },
            )

    def clear_playlist(self, playlist_id: str) -> None:
        """Remove every track from a playlist."""
        self._remove_items(playlist_id, self.playlist_items(playlist_id))

    def trim_playlist(self, playlist_id: str, limit: int = 200) -> int:
        """Remove the oldest tracks until at most ``limit`` remain; how many
        were removed.

        Tracks are added at the end, so the oldest are first. Removal names
        each entry's own id, so a track that is on the playlist twice keeps
        its newer copy.
        """
        items = self.playlist_items(playlist_id)
        excess = items[: max(len(items) - max(limit, 0), 0)]
        self._remove_items(playlist_id, excess)
        return len(excess)

    def _remove_items(self, playlist_id: str, items: list[TidalPlaylistItem]) -> None:
        for start in range(0, len(items), ITEMS_PER_REQUEST):
            batch = items[start : start + ITEMS_PER_REQUEST]
            self._api(
                "DELETE",
                f"/playlists/{playlist_id}/relationships/items",
                user=True,
                context="removing tracks from a TIDAL playlist",
                body={
                    "data": [
                        {
                            "id": item.track_id,
                            "type": "tracks",
                            "meta": {"itemId": item.item_id},
                        }
                        for item in batch
                    ]
                },
            )


def _playlist(item: dict[str, Any]) -> TidalPlaylist:
    """A playlist from the resource TIDAL answers with."""
    attributes = item.get("attributes") or {}
    return TidalPlaylist(
        id=str(item["id"]),
        name=str(attributes.get("name") or ""),
        public=attributes.get("accessType", "PUBLIC") == "PUBLIC",
        tracks_total=int(attributes.get("numberOfItems") or 0),
        last_modified_at=_timestamp(attributes.get("lastModifiedAt")),
        description=str(attributes.get("description") or ""),
    )


def _timestamp(value: Any) -> dt.datetime | None:
    """An ISO 8601 time from TIDAL, or None when absent or unreadable."""
    if not isinstance(value, str) or not value:
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _token(body: dict[str, Any]) -> _Token:
    return _Token(
        value=str(body["access_token"]),
        expires_at=time.monotonic() + float(body.get("expires_in") or 0),
    )


def _is_invalid_grant(response: httpx.Response) -> bool:
    try:
        error = response.json().get("error")
    except ValueError:
        return False
    return error == "invalid_grant"


def _backoff_seconds(attempt: int) -> float:
    return float(2**attempt)


def _may_wait(wait: float) -> bool:
    """Whether a retry may sleep ``wait`` seconds: short, and inside the deadline."""
    return wait <= MAX_RETRY_WAIT_SECONDS and not _wait_crosses_deadline(wait)


def _retry_after(response: httpx.Response) -> float:
    try:
        return max(float(response.headers.get("Retry-After", "")), 1.0)
    except ValueError:
        return 2.0
