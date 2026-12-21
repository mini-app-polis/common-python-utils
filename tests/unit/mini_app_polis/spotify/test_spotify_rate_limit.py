"""A Spotify rate limit longer than a call will wait is raised, not slept on.

Left to spotipy's defaults, its transport retries a 429 inside the request
by sleeping on ``Retry-After`` however long, below ``_call_with_retry``.
These pin the three parts that prevent that: the transport leaves 429
alone, a long wait raises ``SpotifyRateLimited``, and until it ends no
call reaches Spotify.
"""

import importlib

import pytest


@pytest.fixture
def mod(monkeypatch):
    m = importlib.import_module("mini_app_polis.spotify.spotify")
    monkeypatch.setattr(m, "_rate_limited_until", 0.0)
    monkeypatch.setattr(m.time, "sleep", lambda _s: None)
    return m


def _rate_limit(mod, retry_after: int):
    """A 429 carrying ``Retry-After``, whatever SpotifyException is here."""

    class RateLimit(mod.SpotifyException):
        def __init__(self):
            Exception.__init__(self, "429")
            self.http_status = 429
            self.headers = {"Retry-After": str(retry_after)}

    return RateLimit()


def test_the_transport_does_not_retry_429(mod):
    assert 429 not in mod.SPOTIFY_TRANSPORT_RETRY_CODES
    assert {500, 502, 503, 504} <= set(mod.SPOTIFY_TRANSPORT_RETRY_CODES)


def test_both_clients_are_built_without_transport_429_retries(mod, monkeypatch):
    built = []

    class FakeSpotify:
        def __init__(self, **kwargs):
            built.append(kwargs)

    class FakeOAuth:
        def __init__(self, **_kwargs):
            pass

        def refresh_access_token(self, _token):
            return {"access_token": "token"}

    monkeypatch.setattr(mod, "Spotify", FakeSpotify)
    monkeypatch.setattr(mod.spotipy, "Spotify", FakeSpotify)
    monkeypatch.setattr(mod, "SpotifyOAuth", FakeOAuth)
    for name, value in {
        "SPOTIPY_CLIENT_ID": "cid",
        "SPOTIPY_CLIENT_SECRET": "secret",
        "SPOTIPY_REDIRECT_URI": "http://127.0.0.1:8888/callback",
        "SPOTIPY_REFRESH_TOKEN": "refresh",
    }.items():
        monkeypatch.setattr(mod.config, name, value)

    _ = mod.SpotifyAPI().client
    monkeypatch.setattr(mod.config, "SPOTIPY_REFRESH_TOKEN", "")
    _ = mod.SpotifyAPI().client

    assert len(built) == 2
    assert all(
        kw["status_forcelist"] == mod.SPOTIFY_TRANSPORT_RETRY_CODES for kw in built
    )


def test_a_short_wait_is_slept_and_retried(mod, monkeypatch):
    sleeps = []
    monkeypatch.setattr(mod.time, "sleep", sleeps.append)
    calls = []

    def fn():
        calls.append(1)
        if len(calls) == 1:
            raise _rate_limit(mod, 3)
        return "ok"

    assert mod.SpotifyAPI()._call_with_retry(fn, context="testing") == "ok"
    assert sleeps == [3]
    assert mod.rate_limited_until() is None


def test_a_long_wait_raises_at_once_and_is_remembered(mod, monkeypatch):
    monkeypatch.setattr(mod, "_now", lambda: 1_000.0)
    sleeps = []
    monkeypatch.setattr(mod.time, "sleep", sleeps.append)

    def fn():
        raise _rate_limit(mod, 10_090)

    with pytest.raises(mod.SpotifyRateLimited) as caught:
        mod.SpotifyAPI()._call_with_retry(fn, context="listing playlists")

    assert sleeps == []
    assert caught.value.until == 11_090.0
    assert caught.value.retry_after_s == 10_090
    assert mod.rate_limited_until() == 11_090.0


def test_no_call_reaches_spotify_while_limited(mod, monkeypatch):
    monkeypatch.setattr(mod, "_now", lambda: 1_000.0)
    monkeypatch.setattr(mod, "_rate_limited_until", 2_000.0)
    calls = []

    with pytest.raises(mod.SpotifyRateLimited) as caught:
        mod.SpotifyAPI()._call_with_retry(lambda: calls.append(1), context="x")

    assert calls == []
    assert caught.value.retry_after_s == 1_000


def test_calls_resume_once_the_limit_has_passed(mod, monkeypatch):
    monkeypatch.setattr(mod, "_now", lambda: 3_000.0)
    monkeypatch.setattr(mod, "_rate_limited_until", 2_000.0)

    assert mod.SpotifyAPI()._call_with_retry(lambda: "ok", context="x") == "ok"


def test_a_wait_past_the_run_deadline_raises_rate_limited(mod, monkeypatch):
    monkeypatch.setattr(mod, "_wait_crosses_deadline", lambda _s: True)

    def fn():
        raise _rate_limit(mod, 5)  # under the cap: only the deadline refuses it

    with pytest.raises(mod.SpotifyRateLimited):
        mod.SpotifyAPI()._call_with_retry(fn, context="x")


def test_search_track_raises_rather_than_answering_not_found(mod, monkeypatch):
    api = mod.SpotifyAPI()
    api._client = object()
    monkeypatch.setattr(mod, "_rate_limited_until", 9e12)

    with pytest.raises(mod.SpotifyRateLimited):
        api.search_track("Artist", "Title")


def test_create_playlist_raises_rather_than_answering_none(mod, monkeypatch):
    api = mod.SpotifyAPI()
    api._client = object()
    monkeypatch.setattr(mod, "_rate_limited_until", 9e12)

    with pytest.raises(mod.SpotifyRateLimited):
        api.create_playlist("2017-03-04 Somewhere", "desc")


def test_list_playlists_pages_through_the_wrapper(mod):
    pages = {
        0: {"items": [{"name": "a"}], "next": "more"},
        50: {"items": [{"name": "b"}], "next": None},
    }

    class FakeClient:
        def current_user_playlists(self, limit, offset):
            assert limit == 50
            return pages[offset]

    api = mod.SpotifyAPI()
    api._client = FakeClient()

    assert [p["name"] for p in api.list_playlists()] == ["a", "b"]


def test_list_playlists_is_refused_while_limited(mod, monkeypatch):
    api = mod.SpotifyAPI()
    api._client = object()
    monkeypatch.setattr(mod, "_rate_limited_until", 9e12)

    with pytest.raises(mod.SpotifyRateLimited):
        api.list_playlists()
