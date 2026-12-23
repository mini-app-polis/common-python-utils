from __future__ import annotations

import time
from time import time as _now

import requests
import spotipy
from spotipy import Spotify
from spotipy.exceptions import SpotifyException, SpotifyOauthError
from spotipy.oauth2 import CacheHandler, SpotifyOAuth

import mini_app_polis.config as config
from mini_app_polis import logger as logger_mod
from mini_app_polis.deadline import _ensure_time_left, _wait_crosses_deadline

log = logger_mod.get_logger()


# --- Centralized retry helpers ---


def _backoff_seconds(attempt: int, base_seconds: int = 2) -> int:
    return base_seconds * attempt


def _sleep_backoff(attempt: int, base_seconds: int = 2) -> None:
    time.sleep(_backoff_seconds(attempt, base_seconds))


def _is_retryable_spotify_exception(e: SpotifyException) -> bool:
    status = e.http_status
    return status == 429 or (status is not None and status >= 500)


def _rate_limit_seconds(e: SpotifyException, default_seconds: int = 2) -> int:
    try:
        retry_after = int((e.headers or {}).get("Retry-After", default_seconds))
    except Exception:
        retry_after = default_seconds
    return max(1, retry_after)


def _sleep_for_rate_limit(e: SpotifyException, default_seconds: int = 2) -> None:
    time.sleep(_rate_limit_seconds(e, default_seconds))


#: The longest ``Retry-After`` a call waits out in place. Spotify answers a
#: burst with a short wait, which a sleep gets past; an app ban answers with
#: hours, which no sleep should hold a run for. Anything longer raises
#: :class:`SpotifyRateLimited` at once, with or without a run deadline.
MAX_RATE_LIMIT_WAIT_SECONDS = 10

#: The statuses spotipy's own transport retries: its default without 429.
#: A 429 retried by the transport sleeps on ``Retry-After``, however long,
#: below :meth:`SpotifyAPI._call_with_retry`, so neither the run deadline
#: nor the cap above would apply. Without 429 here, the 429 reaches the
#: wrapper as a ``SpotifyException`` carrying the header.
SPOTIFY_TRANSPORT_RETRY_CODES = (500, 502, 503, 504)

#: Wall-clock time until which Spotify has refused this app (0 when it
#: has not). Module state on purpose: a warm Lambda container keeps it
#: between invocations, so the next run asks nothing of Spotify until the
#: block is over instead of finding it again.
_rate_limited_until: float = 0.0


class SpotifyRateLimited(RuntimeError):
    """Spotify refused the app for longer than a call will wait.

    Raised instead of sleeping on a long ``Retry-After``, and raised again
    without a request by every call made before :attr:`until`. Nothing will
    work until then, so a caller should leave Spotify alone for the rest of
    its run and report the block once.
    """

    def __init__(self, until: float, context: str) -> None:
        self.until = until
        self.retry_after_s = max(0, int(until - _now()))
        super().__init__(
            f"Spotify rate limit while {context}: refused for "
            f"{self.retry_after_s} more second(s)"
        )


def rate_limited_until() -> float | None:
    """When the current Spotify rate limit ends (epoch seconds), or None."""
    return _rate_limited_until if _rate_limited_until > _now() else None


def _record_rate_limit(wait_s: float) -> float:
    """Note that Spotify refuses the app for ``wait_s`` seconds from now."""
    global _rate_limited_until
    _rate_limited_until = max(_rate_limited_until, _now() + wait_s)
    return _rate_limited_until


_spotify_api: SpotifyAPI | None = None


class SpotifyTokenExpired(RuntimeError):
    """Spotify refused the refresh token: it has expired or been revoked.

    Spotify answers ``invalid_grant``, and no retry can change that — only a
    person signing in again can. Refresh tokens expire six months after
    sign-in (enforced from 2026-07-20) and refreshing does not extend them.
    Raised instead of :class:`SpotifyOauthError` so a caller can report
    "renew the token" rather than a generic Spotify failure. The message
    never carries the token.
    """


def _is_invalid_grant(e: Exception) -> bool:
    """Whether a token-endpoint error is ``invalid_grant``.

    spotipy puts the OAuth error code on ``.error``; the message is checked
    too, for versions or wrappers that only format it into the text.
    """
    return getattr(e, "error", None) == "invalid_grant" or "invalid_grant" in str(e)


class NoopCacheHandler(CacheHandler):
    """Disable token cache persistence for refresh-token authentication flows."""

    def get_cached_token(self):
        """Always bypass Spotipy token cache reads."""
        return None

    def save_token_to_cache(self, token_info):
        """Ignore Spotipy token cache writes."""
        pass


# --- SpotifyAPI facade class ---


#: Spotify caps both a playlist-items page and a remove request at 100.
_TRIM_PAGE_SIZE = 100

#: Spotify takes at most this many tracks in one add or remove.
ITEMS_PER_REQUEST = 100

#: What :meth:`SpotifyAPI.get_playlist` asks for: a listing's fields, without
#: the tracks themselves.
_PLAYLIST_FIELDS = (
    "id,name,description,uri,type,external_urls,public,collaborative,"
    "snapshot_id,tracks.total,owner(id,display_name)"
)

#: Per-request HTTP timeout (seconds) for every Spotify call this module makes:
#: Web API requests and the OAuth token-refresh POST. spotipy's OAuth managers
#: default to no timeout, so a stalled token refresh could hang a run forever;
#: one explicit value covers both. 5 s keeps Web API calls at spotipy's default.
SPOTIFY_REQUEST_TIMEOUT_SECONDS: float = 5


class SpotifyAPI:
    """Single entry point for Spotify operations.

    This mirrors the pattern used by GoogleAPI: one object owns auth/client and provides
    stable methods with consistent retry behavior.
    """

    def __init__(self):
        self._client: Spotify | None = None

    @classmethod
    def from_env(cls) -> SpotifyAPI:
        """Create a Spotify facade configured from environment variables."""
        return cls()

    @property
    def client(self) -> Spotify:
        """Return an authenticated Spotify client, initializing it lazily."""
        if self._client is not None:
            return self._client

        if config.SPOTIPY_REFRESH_TOKEN:
            log.debug("🔄 Using refresh-token authentication.")
            self._client = self._client_from_refresh()
        else:
            log.debug("⚙️ Using OAuth (local interactive) authentication.")
            self._client = spotipy.Spotify(
                auth_manager=SpotifyOAuth(
                    client_id=config.SPOTIPY_CLIENT_ID,
                    client_secret=config.SPOTIPY_CLIENT_SECRET,
                    redirect_uri=config.SPOTIPY_REDIRECT_URI,
                    scope="playlist-modify-public playlist-modify-private",
                    cache_path=".cache-ci",
                    open_browser=False,
                    requests_timeout=SPOTIFY_REQUEST_TIMEOUT_SECONDS,
                ),
                requests_timeout=SPOTIFY_REQUEST_TIMEOUT_SECONDS,
                status_forcelist=SPOTIFY_TRANSPORT_RETRY_CODES,
            )

        return self._client

    def _client_from_refresh(self) -> Spotify:
        client_id = config.SPOTIPY_CLIENT_ID
        client_secret = config.SPOTIPY_CLIENT_SECRET
        redirect_uri = config.SPOTIPY_REDIRECT_URI
        refresh_token = config.SPOTIPY_REFRESH_TOKEN

        log.debug(
            f"Loaded env vars: "
            f"client_id={'set' if client_id else 'unset'}, "
            f"client_secret={'set' if client_secret else 'unset'}, "
            f"redirect_uri={'set' if redirect_uri else 'unset'}, "
            f"refresh_token={'set' if refresh_token else 'unset'}"
        )

        if not all([client_id, client_secret, redirect_uri, refresh_token]):
            log.critical("Missing one or more required Spotify credentials.")
            raise ValueError("Missing one or more required Spotify credentials.")

        auth_manager = SpotifyOAuth(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            scope="playlist-modify-public playlist-modify-private",
            cache_handler=NoopCacheHandler(),
            requests_timeout=SPOTIFY_REQUEST_TIMEOUT_SECONDS,
        )

        max_retries = 3
        base_backoff_seconds = 2

        for attempt in range(1, max_retries + 1):
            try:
                log.debug(
                    f"Refreshing Spotify access token (attempt {attempt}/{max_retries})..."
                )
                token_info = auth_manager.refresh_access_token(refresh_token)
                log.info("✅ Obtained new Spotify access token.")
                return Spotify(
                    auth=token_info["access_token"],
                    requests_timeout=SPOTIFY_REQUEST_TIMEOUT_SECONDS,
                    status_forcelist=SPOTIFY_TRANSPORT_RETRY_CODES,
                )

            except SpotifyOauthError as e:
                if _is_invalid_grant(e):
                    log.error(
                        "❌ Spotify refused the refresh token (invalid_grant): it "
                        "has expired or been revoked. Re-authorise to renew it."
                    )
                    raise SpotifyTokenExpired(
                        "Spotify refresh token expired or revoked (invalid_grant)"
                    ) from None
                log.warning(
                    f"Spotify token refresh failed "
                    f"(attempt {attempt}/{max_retries}): {e}"
                )
                if attempt < max_retries:
                    _sleep_backoff(attempt, base_seconds=base_backoff_seconds)
                    continue
                log.error("❌ Exceeded maximum retries while refreshing Spotify token.")
                raise

            except requests.exceptions.RequestException as e:
                log.warning(
                    f"Spotify token refresh failed "
                    f"(attempt {attempt}/{max_retries}): {e}"
                )

                if attempt < max_retries:
                    _sleep_backoff(attempt, base_seconds=base_backoff_seconds)
                    continue

                log.error("❌ Exceeded maximum retries while refreshing Spotify token.")
                raise

            except Exception as e:
                log.error(
                    f"❌ Unexpected error while refreshing Spotify token: {e}",
                    exc_info=True,
                )
                raise

    def _call_with_retry(self, fn, *, context: str, max_retries: int = 3):
        # Inside mini_app_polis.deadline.run_deadline: no attempt starts past
        # the deadline, and a wait that would cross it re-raises instead.
        # A 429 it will not wait out (longer than MAX_RATE_LIMIT_WAIT_SECONDS,
        # past the deadline, or out of attempts) is recorded and raised as
        # SpotifyRateLimited; until it ends, no call reaches Spotify at all.
        until = rate_limited_until()
        if until is not None:
            raise SpotifyRateLimited(until, context)
        last_error: Exception | None = None
        # Cleared on the way out: a caught exception left in a local closes a
        # cycle through this frame that keeps every caller's frame, and its
        # locals, alive until a full garbage collection (see
        # mini_app_polis.google._retry.execute_with_retry).
        try:
            for attempt in range(1, max_retries + 1):
                _ensure_time_left(context, last_error)
                try:
                    return fn()
                except requests.exceptions.ReadTimeout as e:
                    last_error = e
                    log.warning(
                        f"Spotify timeout while {context} (attempt {attempt}/{max_retries}): {e}"
                    )
                    if attempt < max_retries and not _wait_crosses_deadline(
                        _backoff_seconds(attempt)
                    ):
                        _sleep_backoff(attempt)
                        continue
                    raise
                except SpotifyException as e:
                    last_error = e
                    if e.http_status == 429:
                        wait_s = _rate_limit_seconds(e)
                        if wait_s <= MAX_RATE_LIMIT_WAIT_SECONDS and not (
                            _wait_crosses_deadline(wait_s)
                        ):
                            if attempt < max_retries:
                                log.warning(
                                    f"Rate limited by Spotify API while {context}. Respecting Retry-After."
                                )
                                _sleep_for_rate_limit(e)
                                continue
                            # Short waits, every attempt refused: the burst
                            # outlasted the retries, not a ban to remember.
                            raise
                        until = _record_rate_limit(wait_s)
                        log.error(
                            f"Spotify refused the app while {context}: "
                            f"Retry-After {wait_s}s — leaving Spotify alone until then"
                        )
                        raise SpotifyRateLimited(until, context) from e
                    if (
                        e.http_status != 429
                        and _is_retryable_spotify_exception(e)
                        and attempt < max_retries
                        and not _wait_crosses_deadline(_backoff_seconds(attempt))
                    ):
                        log.warning(
                            f"Retryable Spotify error while {context} (attempt {attempt}/{max_retries}): {e}"
                        )
                        _sleep_backoff(attempt)
                        continue
                    raise
        finally:
            last_error = None

    # --- Public facade methods ---

    def search_track(self, artist: str, title: str) -> str | None:
        """Search Spotify for an artist/title pair and return the best track URI."""
        sp = self.client
        query = f"artist:{artist} track:{title}"

        try:
            results = self._call_with_retry(
                lambda: sp.search(q=query, type="track", limit=1),
                context=f"searching track '{artist} - {title}'",
            )
        except SpotifyRateLimited:
            # "Could not search" must not read as "no such track".
            raise
        except Exception as e:
            log.error(f"Unexpected error during Spotify search: {e}", exc_info=True)
            return None

        tracks = results.get("tracks", {}).get("items", [])
        if not tracks:
            log.warning(
                f"No track found for the given artist/title: {artist} - {title}"
            )
            return None

        found_artist = (
            tracks[0]["artists"][0]["name"]
            if tracks[0].get("artists")
            else "Unknown Artist"
        )
        found_title = tracks[0].get("name", "Unknown Title")
        string_original_track = f"{artist} - {title}"
        string_found_track = f"{found_artist} - {found_title}"

        if string_original_track.lower() != string_found_track.lower():
            log.warning(
                f"Original track: {string_original_track} (URI: {tracks[0]['uri']})"
            )
            log.warning(f"Found track: {string_found_track} (URI: {tracks[0]['uri']})")
        else:
            log.info(f"Found track: {string_found_track} (URI: {tracks[0]['uri']})")

        return tracks[0]["uri"]

    def create_playlist(self, name: str, description: str) -> str | None:
        """Create a Spotify playlist and return its playlist ID."""
        sp = self.client
        try:
            user_id = self._call_with_retry(
                lambda: sp.current_user()["id"], context="getting current user"
            )
            playlist = self._call_with_retry(
                lambda: sp.user_playlist_create(
                    user=user_id, name=name, public=True, description=description
                ),
                context=f"creating playlist '{name}'",
            )
            playlist_id = playlist["id"]
            log.info(f"✅ Created Spotify playlist '{name}' (ID: {playlist_id})")
            return playlist_id
        except SpotifyRateLimited:
            raise
        except Exception as e:
            log.error(f"❌ Failed to create playlist '{name}': {e}")
            return None

    def update_playlist_description(self, playlist_id: str, description: str) -> None:
        """Set a playlist's description. Raises if Spotify refuses."""
        sp = self.client
        self._call_with_retry(
            lambda: sp.playlist_change_details(playlist_id, description=description),
            context=f"updating the description of playlist {playlist_id}",
        )

    def get_playlist(self, playlist_id: str) -> dict:
        """One playlist as Spotify holds it now, in the raw shape
        :meth:`list_playlists` gives. Raises if Spotify does."""
        sp = self.client
        return dict(
            self._call_with_retry(
                lambda: sp.playlist(playlist_id, fields=_PLAYLIST_FIELDS),
                context=f"reading playlist {playlist_id}",
            )
        )

    def add_tracks_to_specific_playlist(
        self, playlist_id: str, uris: list[str], allowDuplicates: bool = False
    ) -> None:
        """Add track URIs to a playlist with optional duplicate preservation.

        In order, in batches Spotify accepts. Raises when Spotify does, so a
        failure on a later batch leaves the earlier ones added.
        """
        if not playlist_id:
            raise ValueError("Missing playlist_id parameter.")
        if not uris:
            log.warning("No tracks to add.")
            return

        unique_uris = list(dict.fromkeys(uris))
        if len(unique_uris) != len(uris):
            log.info(
                f"Removed {len(uris) - len(unique_uris)} duplicate track(s) from input list."
            )

        sp = self.client

        if allowDuplicates:
            uris_to_add = unique_uris
        else:
            existing_uris = set()
            offset = 0
            while True:
                resp = self._call_with_retry(
                    lambda offset=offset: sp.playlist_items(
                        playlist_id,
                        fields="items.track.uri,total,next",
                        additional_types=["track"],
                        limit=100,
                        offset=offset,
                    ),
                    context=f"fetching playlist items for {playlist_id}",
                )
                for item in resp.get("items", []) or []:
                    track = item.get("track")
                    if track and "uri" in track:
                        existing_uris.add(track["uri"])
                if not resp.get("next"):
                    break
                offset += 100

            uris_to_add = [uri for uri in unique_uris if uri not in existing_uris]
            skipped = len(unique_uris) - len(uris_to_add)
            if skipped > 0:
                log.info(f"Skipped {skipped} track(s) already present in the playlist.")

        if not uris_to_add:
            log.info(
                "No new tracks to add after filtering existing tracks."
                if not allowDuplicates
                else "No tracks to add."
            )
            return

        # Spotify refuses a request for more than its limit whole, so a long
        # list sent at once would add nothing.
        for start in range(0, len(uris_to_add), ITEMS_PER_REQUEST):
            batch = uris_to_add[start : start + ITEMS_PER_REQUEST]
            self._call_with_retry(
                lambda batch=batch: sp.playlist_add_items(playlist_id, batch),
                context=f"adding {len(batch)} tracks to playlist {playlist_id}",
            )
        log.info(f"Added {len(uris_to_add)} track(s) to playlist {playlist_id}.")

    def get_playlist_tracks(self, playlist_id: str) -> list[str]:
        """Return all track URIs currently present in a playlist.

        Never raises: a failure is logged and answered with ``[]``. Use
        :meth:`playlist_track_uris` where "could not read" must not look
        like "empty".
        """
        try:
            return self.playlist_track_uris(playlist_id)
        except Exception as e:
            log.error(
                f"❌ Failed to retrieve playlist tracks for {playlist_id}: {e}",
                exc_info=True,
            )
            return []

    def playlist_track_uris(self, playlist_id: str) -> list[str]:
        """Return all track URIs in a playlist. Raises if Spotify does."""
        if not playlist_id:
            return []

        sp = self.client
        tracks: list[str] = []
        offset = 0
        while True:
            response = self._call_with_retry(
                lambda offset=offset: sp.playlist_items(
                    playlist_id,
                    fields="items.track.uri,total,next",
                    additional_types=["track"],
                    limit=100,
                    offset=offset,
                ),
                context=f"fetching playlist tracks for {playlist_id}",
            )
            for item in response.get("items") or []:
                track = item.get("track")
                if track and "uri" in track:
                    tracks.append(track["uri"])
            if not response.get("next"):
                break
            offset += 100
        return tracks

    def clear_playlist(self, playlist_id: str) -> None:
        """Remove all tracks from a playlist, leaving it empty.

        Reads the current tracks, then removes them in batches. A
        playlist that is already empty is left alone.

        Raises when Spotify does, rather than logging and returning: a
        caller that clears and then refills a playlist would otherwise
        report success while appending to the old contents — the playlist
        doubled and nobody told.
        """
        uris = self.playlist_track_uris(playlist_id)
        if not uris:
            log.info(f"Playlist {playlist_id} is already empty")
            return

        sp = self.client
        for i in range(0, len(uris), ITEMS_PER_REQUEST):
            batch = uris[i : i + ITEMS_PER_REQUEST]
            self._call_with_retry(
                lambda batch=batch: sp.playlist_remove_all_occurrences_of_items(
                    playlist_id, batch
                ),
                context=f"clearing playlist {playlist_id} (batch of {len(batch)})",
            )
        log.info(f"Cleared {len(uris)} tracks from playlist {playlist_id}")

    def list_playlists(self) -> list[dict]:
        """Every playlist on the account, as Spotify's raw dicts.

        Pages ``current_user_playlists`` through :meth:`_call_with_retry`,
        so a listing honours the run deadline and the rate-limit rules like
        every other call. Raises when Spotify does.
        """
        sp = self.client
        items: list[dict] = []
        offset = 0
        while True:
            page = self._call_with_retry(
                lambda offset=offset: sp.current_user_playlists(
                    limit=50, offset=offset
                ),
                context="listing playlists",
            )
            items.extend(page.get("items") or [])
            if not page.get("next"):
                return items
            offset += 50

    def find_playlist_by_name(self, name: str):
        """Find a user playlist by exact name: ``{"id", "data"}``, or None.

        Pages through every playlist on the account, not only the first 50:
        once the account holds more, reading one page would report a
        playlist that exists as missing, and the caller would create a
        second one under the same name. Raises when Spotify does, for the
        same reason: "could not look" answered as "not there" also ends in
        a duplicate.
        """
        sp = (
            self._client_from_refresh() if config.SPOTIPY_REFRESH_TOKEN else self.client
        )
        offset = 0
        while True:
            results = self._call_with_retry(
                lambda offset=offset: sp.current_user_playlists(
                    limit=50, offset=offset
                ),
                context="listing playlists",
            )
            for playlist in results.get("items", []) or []:
                if playlist.get("name") == name:
                    log.info(
                        f"✅ Match found: {playlist.get('name')} (ID={playlist.get('id')})"
                    )
                    return {"id": playlist["id"], "data": playlist}
            if not results.get("next"):
                break
            offset += 50

        log.warning(f"⚠️ No playlist found with name '{name}'")
        return None

    def trim_playlist_to_limit(
        self, limit: int = 200, playlist_id: str | None = None
    ) -> None:
        """Remove oldest playlist items until the playlist is at or under the limit.

        ``playlist_id`` defaults to ``config.SPOTIFY_PLAYLIST_ID``, so callers
        that relied on the env var keep working; pass it to trim any other
        playlist.

        Removal is by position, and repeats until the playlist is within
        the limit. Both matter once a playlist is well past it: one pass
        slices a single page of items, so it removes at most a page's worth,
        and removing by URI would take every other copy of a repeated
        track with it, including recent ones.
        """
        target = playlist_id or config.SPOTIFY_PLAYLIST_ID
        if not target:
            raise OSError(
                "No playlist to trim: pass playlist_id or set SPOTIFY_PLAYLIST_ID."
            )

        sp = self.client
        removed = 0
        previous_total: int | None = None

        while True:
            page = self._call_with_retry(
                lambda: sp.playlist_items(
                    target,
                    fields="items.track.uri,total",
                    additional_types=["track"],
                    limit=_TRIM_PAGE_SIZE,
                    offset=0,
                ),
                context="fetching current playlist items",
            )
            total = page.get("total") or 0

            if total <= limit:
                if removed:
                    log.info(
                        f"Removed {removed} old tracks to stay under {limit} "
                        f"({total} remaining)."
                    )
                else:
                    log.info(
                        f"Playlist is within limit ({total}/{limit}); "
                        "no tracks removed."
                    )
                return

            # Every pass must shrink the playlist. If one did not, stop
            # rather than call Spotify in a loop that cannot terminate.
            if previous_total is not None and total >= previous_total:
                log.warning(
                    f"Playlist total did not fall after a removal ({total}/{limit}); "
                    "stopping."
                )
                return
            previous_total = total

            items = page.get("items") or []
            batch = [
                {"uri": item["track"]["uri"], "positions": [position]}
                for position, item in enumerate(items[: total - limit])
                if isinstance(item, dict)
                and isinstance(item.get("track"), dict)
                and item["track"].get("uri")
            ]
            if not batch:
                log.warning(
                    f"Playlist is over its limit ({total}/{limit}) but the oldest "
                    "items carry no track URIs; nothing to remove."
                )
                return

            self._call_with_retry(
                lambda b=batch: sp.playlist_remove_specific_occurrences_of_items(
                    target, b
                ),
                context=f"removing {len(batch)} tracks",
            )
            removed += len(batch)


def get_spotify_client() -> Spotify:
    """Return Spotify client, preferring refresh-token flow in CI."""
    global _spotify_api
    if _spotify_api is None:
        _spotify_api = SpotifyAPI.from_env()
    return _spotify_api.client


def get_spotify_client_from_refresh() -> Spotify:
    """Return a Spotify client authenticated through refresh-token flow."""
    global _spotify_api
    if _spotify_api is None:
        _spotify_api = SpotifyAPI.from_env()
    return _spotify_api._client_from_refresh()


# --- Singleton accessor for SpotifyAPI ---


def _get_api() -> SpotifyAPI:
    global _spotify_api
    if _spotify_api is None:
        _spotify_api = SpotifyAPI.from_env()
    return _spotify_api


def search_track(artist: str, title: str) -> str | None:
    """Search Spotify for an artist/title pair and return the best track URI."""
    return _get_api().search_track(artist, title)


def trim_playlist_to_limit(limit: int = 200) -> None:
    """Trim the configured playlist to a maximum number of tracks."""
    _get_api().trim_playlist_to_limit(limit)


def create_playlist(
    name: str,
    description: str = "Generated automatically by Deejay Marvel Automation Tools. Set history: https://wcs.kaianolevine.com/sets/",
) -> str | None:
    """Create a Spotify playlist and return its playlist ID."""
    return _get_api().create_playlist(name, description)


def add_tracks_to_playlist(uris: list[str], allowDuplicates: bool = False) -> None:
    """Add tracks to the configured default Spotify playlist."""
    if not config.SPOTIFY_PLAYLIST_ID:
        raise ValueError("SPOTIFY_PLAYLIST_ID is not set")
    _get_api().add_tracks_to_specific_playlist(
        config.SPOTIFY_PLAYLIST_ID, uris, allowDuplicates=allowDuplicates
    )


def add_tracks_to_specific_playlist(
    playlist_id: str, uris: list[str], allowDuplicates: bool = False
) -> None:
    """Add tracks to a specific Spotify playlist ID."""
    _get_api().add_tracks_to_specific_playlist(
        playlist_id, uris, allowDuplicates=allowDuplicates
    )


def find_playlist_by_name(name: str):
    """Find a playlist by exact name in the current Spotify account."""
    return _get_api().find_playlist_by_name(name)


def get_playlist_tracks(playlist_id: str) -> list[str]:
    """Return all track URIs in a specific Spotify playlist."""
    return _get_api().get_playlist_tracks(playlist_id)


def clear_playlist(playlist_id: str) -> None:
    """Remove all tracks from a specific Spotify playlist."""
    _get_api().clear_playlist(playlist_id)
