"""mini_app_polis.tidal against TIDAL's API v2, with HTTP replaced by a
recording transport: tokens, search, playlist writes, paging, retries and
the refused refresh token."""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest

from mini_app_polis import deadline
from mini_app_polis.tidal import (
    TidalAPI,
    TidalPlaylist,
    TidalPlaylistItem,
    TidalTokenExpired,
    TidalTrack,
    TidalUserTokenRequired,
    missing_tidal_credentials,
)
from mini_app_polis.tidal import tidal as tidal_mod

Handler = Callable[[httpx.Request], httpx.Response]


class Tidal:
    """TIDAL's token and API endpoints, answering from routes a test sets."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.routes: dict[tuple[str, str], list[httpx.Response] | Handler] = {}
        self.token_forms: list[dict[str, str]] = []

    def route(
        self, method: str, path: str, *responses: httpx.Response | Handler
    ) -> None:
        self.routes[(method, path)] = (
            responses[0]
            if len(responses) == 1 and callable(responses[0])
            else list(responses)  # type: ignore[assignment]
        )

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if str(request.url) == tidal_mod.TIDAL_TOKEN_URL:
            form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
            self.token_forms.append(form)
            answer = self.routes.get(("POST", "token"))
            if answer is not None:
                return answer(request) if callable(answer) else answer.pop(0)
            grant = form["grant_type"]
            return httpx.Response(
                200, json={"access_token": f"{grant}-token", "expires_in": 3600}
            )
        key = (request.method, request.url.path.removeprefix("/v2"))
        answer = self.routes[key]
        return answer(request) if callable(answer) else answer.pop(0)

    def api(self, **kwargs: Any) -> TidalAPI:
        # Unpaced unless a test asks: pacing would add waits every test sees.
        kwargs.setdefault("min_interval", 0)
        return TidalAPI(
            "client-id",
            "client-secret",
            http=httpx.Client(transport=httpx.MockTransport(self.handler)),
            **kwargs,
        )

    def calls(self, method: str, path: str) -> list[httpx.Request]:
        return [
            r
            for r in self.requests
            if r.method == method and r.url.path.removeprefix("/v2") == path
        ]


@pytest.fixture
def tidal() -> Tidal:
    return Tidal()


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    waits: list[float] = []
    monkeypatch.setattr(tidal_mod.time, "sleep", waits.append)
    return waits


def _json(request: httpx.Request) -> Any:
    return json.loads(request.content)


# --- Credentials ----------------------------------------------------------------


def test_from_env_skips_tidal_without_client_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TIDAL_CLIENT_ID", raising=False)
    monkeypatch.setenv("TIDAL_CLIENT_SECRET", " ")
    assert missing_tidal_credentials() == ["TIDAL_CLIENT_ID", "TIDAL_CLIENT_SECRET"]
    assert TidalAPI.from_env() is None


def test_from_env_reads_the_credentials_and_the_owners_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TIDAL_CLIENT_ID", "id")
    monkeypatch.setenv("TIDAL_CLIENT_SECRET", "secret")
    monkeypatch.delenv("TIDAL_REFRESH_TOKEN", raising=False)
    monkeypatch.delenv("TIDAL_COUNTRY_CODE", raising=False)
    api = TidalAPI.from_env()
    assert api is not None and not api.can_write and api.country_code == "US"

    monkeypatch.setenv("TIDAL_REFRESH_TOKEN", "refresh")
    monkeypatch.setenv("TIDAL_COUNTRY_CODE", "GB")
    api = TidalAPI.from_env()
    assert api is not None and api.can_write and api.country_code == "GB"


# --- Search -------------------------------------------------------------------


def test_search_uses_an_app_token_and_reads_the_included_tracks(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/searchResults",
        httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": "Cara Smith Song",
                        "type": "searchResults",
                        "relationships": {
                            "tracks": {
                                "data": [
                                    {"id": "11", "type": "tracks"},
                                    {"id": "12", "type": "tracks"},
                                ]
                            }
                        },
                    }
                ],
                "included": [
                    {
                        "id": "11",
                        "type": "tracks",
                        "attributes": {
                            "title": "Song",
                            "version": "Radio Edit",
                            "duration": "PT2M58S",
                            "isrc": "USABC1234567",
                        },
                        "relationships": {
                            "artists": {
                                "data": [
                                    {"id": "a2", "type": "artists"},
                                    {"id": "gone", "type": "artists"},
                                    {"id": "a1", "type": "artists"},
                                ]
                            }
                        },
                    },
                    {"id": "a1", "type": "artists", "attributes": {"name": "Guest"}},
                    {
                        "id": "a2",
                        "type": "artists",
                        "attributes": {"name": "Cara Smith"},
                    },
                    {
                        "id": "12",
                        "type": "tracks",
                        "attributes": {"title": "Song (Live)"},
                    },
                ],
            },
        ),
    )
    tracks = tidal.api().search_tracks(" Cara Smith Song ")
    assert tracks == [
        TidalTrack(
            "11",
            "Song",
            "Radio Edit",
            178.0,
            "USABC1234567",
            artists=("Cara Smith", "Guest"),
        ),
        TidalTrack("12", "Song (Live)", None, None, None),
    ]
    (search,) = tidal.calls("GET", "/searchResults")
    assert (
        search.url.params["filter[query]"] == "Cara Smith Song"
        and search.url.params["countryCode"] == "US"
        and search.url.params["include"] == "tracks,tracks.artists"
    )
    assert search.headers["Authorization"] == "Bearer client_credentials-token"
    assert tidal.token_forms == [
        {
            "grant_type": "client_credentials",
            "client_id": "client-id",
            "client_secret": "client-secret",
        }
    ]


def test_search_reads_a_single_search_result_as_well(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/searchResults",
        httpx.Response(
            200,
            json={
                "data": {
                    "id": "a",
                    "type": "searchResults",
                    "relationships": {
                        "tracks": {"data": [{"id": "7", "type": "tracks"}]}
                    },
                },
                "included": [
                    {"id": "7", "type": "tracks", "attributes": {"title": "A"}}
                ],
            },
        ),
    )
    assert tidal.api().search_tracks("a") == [TidalTrack("7", "A", None, None, None)]


def test_search_never_puts_the_query_in_the_path(tidal: Tidal) -> None:
    # TIDAL refuses the query as a resource id (400, Invalid resource ID).
    tidal.route("GET", "/searchResults", httpx.Response(200, json={"data": []}))
    tidal.api().search_tracks("Lost In Space")
    (search,) = tidal.calls("GET", "/searchResults")
    assert search.url.path == "/v2/searchResults"


def test_an_empty_search_asks_tidal_nothing(tidal: Tidal) -> None:
    assert tidal.api().search_tracks("  ") == []
    assert tidal.requests == []


def test_the_app_token_is_reused_until_it_nears_expiry(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/searchResults",
        lambda _r: httpx.Response(200, json={"data": []}),
    )
    api = tidal.api()
    api.search_tracks("a")
    api.search_tracks("a")
    assert len(tidal.token_forms) == 1
    api._app_token.expires_at = 0  # type: ignore[union-attr]
    api.search_tracks("a")
    assert len(tidal.token_forms) == 2


# --- The owner's playlists ------------------------------------------------------


def test_writes_need_the_owners_token(tidal: Tidal) -> None:
    with pytest.raises(TidalUserTokenRequired):
        tidal.api().create_playlist("Set", "desc")
    assert tidal.requests == []


def test_create_playlist_with_the_refreshed_user_token(tidal: Tidal) -> None:
    tidal.route(
        "POST",
        "/playlists",
        httpx.Response(201, json={"data": {"id": "pl-1", "type": "playlists"}}),
    )
    api = tidal.api(refresh_token="refresh")
    assert api.create_playlist("2026-01-03 Venue", "Set from the night") == "pl-1"
    (create,) = tidal.calls("POST", "/playlists")
    assert create.headers["Authorization"] == "Bearer refresh_token-token"
    assert create.headers["Content-Type"] == "application/vnd.api+json"
    assert _json(create) == {
        "data": {
            "type": "playlists",
            "attributes": {
                "name": "2026-01-03 Venue",
                "description": "Set from the night",
                "accessType": "PUBLIC",
            },
        }
    }
    assert tidal.token_forms[0]["grant_type"] == "refresh_token"
    assert tidal.token_forms[0]["refresh_token"] == "refresh"
    assert tidal.token_forms[0]["scope"].split() == list(tidal_mod.USER_SCOPES)


def test_an_unlisted_playlist(tidal: Tidal) -> None:
    tidal.route(
        "POST", "/playlists", httpx.Response(201, json={"data": {"id": "pl-2"}})
    )
    tidal.api(refresh_token="r").create_playlist("Private", "", public=False)
    assert _json(tidal.calls("POST", "/playlists")[0])["data"]["attributes"][
        "accessType"
    ] == ("UNLISTED")


def test_a_refused_refresh_token_raises_and_is_not_retried(tidal: Tidal) -> None:
    tidal.route("POST", "token", httpx.Response(400, json={"error": "invalid_grant"}))
    with pytest.raises(TidalTokenExpired):
        tidal.api(refresh_token="old").create_playlist("Set", "")
    assert len(tidal.token_forms) == 1


def test_another_token_error_raises_as_an_http_error(tidal: Tidal) -> None:
    tidal.route("POST", "token", httpx.Response(401, text="not json"))
    with pytest.raises(httpx.HTTPStatusError):
        tidal.api().search_tracks("a")


def test_find_playlist_by_name_follows_pages(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/playlists",
        httpx.Response(
            200,
            json={
                "data": [{"id": "a", "attributes": {"name": "Other"}}],
                "links": {"self": "/playlists", "next": "/playlists?page[cursor]=c2"},
            },
        ),
        httpx.Response(
            200,
            json={
                "data": [{"id": "b", "attributes": {"name": "2026-01-03 Venue"}}],
                "links": {},
            },
        ),
        httpx.Response(200, json={"data": [], "links": {}}),
    )
    api = tidal.api(refresh_token="r")
    assert api.find_playlist_by_name("2026-01-03 Venue") == TidalPlaylist(
        "b", "2026-01-03 Venue"
    )
    first, second = tidal.calls("GET", "/playlists")
    assert first.url.params["filter[owners.id]"] == "me"
    assert second.url.params["page[cursor]"] == "c2"
    assert api.find_playlist_by_name("Missing") is None


def test_add_tracks_in_batches_of_fifty(tidal: Tidal) -> None:
    tidal.route(
        "POST",
        "/playlists/pl/relationships/items",
        lambda _r: httpx.Response(201, json={"data": [], "links": {"self": "x"}}),
    )
    tidal.api(refresh_token="r").add_tracks("pl", [str(n) for n in range(120)])
    batches = [
        _json(r)["data"]
        for r in tidal.calls("POST", "/playlists/pl/relationships/items")
    ]
    assert [len(b) for b in batches] == [50, 50, 20]
    assert batches[0][0] == {"id": "0", "type": "tracks"}
    assert batches[2][-1] == {"id": "119", "type": "tracks"}


def test_playlist_items_keeps_tracks_with_their_entry_ids(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/playlists/pl/relationships/items",
        httpx.Response(
            200,
            json={
                "data": [
                    {"id": "1", "type": "tracks", "meta": {"itemId": "e1"}},
                    {"id": "v", "type": "videos", "meta": {"itemId": "e2"}},
                    {"id": "2", "type": "tracks"},
                ],
                "links": {},
            },
        ),
    )
    assert tidal.api(refresh_token="r").playlist_items("pl") == [
        TidalPlaylistItem("1", "e1")
    ]


def test_clear_playlist_removes_every_entry(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/playlists/pl/relationships/items",
        httpx.Response(
            200,
            json={
                "data": [
                    {"id": str(n), "type": "tracks", "meta": {"itemId": f"e{n}"}}
                    for n in range(60)
                ],
                "links": {},
            },
        ),
    )
    tidal.route(
        "DELETE", "/playlists/pl/relationships/items", lambda _r: httpx.Response(204)
    )
    tidal.api(refresh_token="r").clear_playlist("pl")
    removals = [
        _json(r)["data"]
        for r in tidal.calls("DELETE", "/playlists/pl/relationships/items")
    ]
    assert [len(r) for r in removals] == [50, 10]
    assert removals[0][0] == {"id": "0", "type": "tracks", "meta": {"itemId": "e0"}}


def test_clearing_an_empty_playlist_removes_nothing(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/playlists/pl/relationships/items",
        httpx.Response(200, json={"data": []}),
    )
    tidal.api(refresh_token="r").clear_playlist("pl")
    assert tidal.calls("DELETE", "/playlists/pl/relationships/items") == []


def _items(tidal: Tidal, track_ids: list[str]) -> None:
    tidal.route(
        "GET",
        "/playlists/pl/relationships/items",
        httpx.Response(
            200,
            json={
                "data": [
                    {"id": t, "type": "tracks", "meta": {"itemId": f"e{n}"}}
                    for n, t in enumerate(track_ids)
                ],
                "links": {},
            },
        ),
    )
    tidal.route(
        "DELETE", "/playlists/pl/relationships/items", lambda _r: httpx.Response(204)
    )


def test_trim_removes_the_oldest_entries_beyond_the_limit(tidal: Tidal) -> None:
    # "a" is on the playlist twice: only its older entry goes.
    _items(tidal, ["a", "b", "c", "a", "d"])

    removed = tidal.api(refresh_token="r").trim_playlist("pl", limit=3)

    assert removed == 2
    (call,) = tidal.calls("DELETE", "/playlists/pl/relationships/items")
    assert _json(call)["data"] == [
        {"id": "a", "type": "tracks", "meta": {"itemId": "e0"}},
        {"id": "b", "type": "tracks", "meta": {"itemId": "e1"}},
    ]


def test_trim_within_the_limit_removes_nothing(tidal: Tidal) -> None:
    _items(tidal, ["a", "b"])

    assert tidal.api(refresh_token="r").trim_playlist("pl") == 0
    assert tidal.calls("DELETE", "/playlists/pl/relationships/items") == []


def test_trim_to_a_negative_limit_empties_the_playlist(tidal: Tidal) -> None:
    _items(tidal, ["a", "b"])
    assert tidal.api(refresh_token="r").trim_playlist("pl", limit=-1) == 2


# --- Retries --------------------------------------------------------------------


def test_429_waits_its_retry_after_and_5xx_backs_off(
    tidal: Tidal, no_sleep: list[float]
) -> None:
    tidal.route(
        "GET",
        "/searchResults",
        httpx.Response(429, headers={"Retry-After": "3"}),
        httpx.Response(503),
        httpx.Response(200, json={"data": []}),
    )
    assert tidal.api().search_tracks("a") == []
    assert no_sleep == [3.0, 4.0]


def test_errors_that_outlast_the_retries_raise(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/searchResults",
        *[httpx.Response(500) for _ in range(3)],
    )
    with pytest.raises(httpx.HTTPStatusError):
        tidal.api().search_tracks("a")


def test_a_timeout_is_retried_then_raised(tidal: Tidal, no_sleep: list[float]) -> None:
    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    tidal.route("GET", "/searchResults", timeout)
    with pytest.raises(httpx.ReadTimeout):
        tidal.api().search_tracks("a")
    assert no_sleep == [2.0, 4.0]


def test_no_retry_wait_crosses_the_run_deadline(
    tidal: Tidal, no_sleep: list[float]
) -> None:
    tidal.route(
        "GET",
        "/searchResults",
        httpx.Response(429, headers={"Retry-After": "120"}),
    )
    api = tidal.api()
    with deadline.run_deadline(30), pytest.raises(httpx.HTTPStatusError):
        api.search_tracks("a")
    assert no_sleep == []


def test_a_retry_after_longer_than_the_cap_is_not_slept(
    tidal: Tidal, no_sleep: list[float]
) -> None:
    """No run deadline at all, and still no long sleep."""
    tidal.route(
        "GET",
        "/searchResults",
        httpx.Response(429, headers={"Retry-After": "600"}),
    )
    with pytest.raises(httpx.HTTPStatusError):
        tidal.api().search_tracks("a")
    assert no_sleep == []
    assert len(tidal.calls("GET", "/searchResults")) == 1


def test_a_retry_after_at_the_cap_is_still_slept(
    tidal: Tidal, no_sleep: list[float]
) -> None:
    tidal.route(
        "GET",
        "/searchResults",
        httpx.Response(429, headers={"Retry-After": "10"}),
        httpx.Response(200, json={"data": []}),
    )
    assert tidal.api().search_tracks("a") == []
    assert no_sleep == [10.0]


def _paced_client(
    tidal: Tidal, monkeypatch: pytest.MonkeyPatch
) -> tuple[TidalAPI, list[float], list[float]]:
    """A client paced at 0.5s on a clock that moves only when it sleeps or a
    test moves it: ``(api, clock, waits)``."""
    clock = [100.0]
    waits: list[float] = []

    def sleep(seconds: float) -> None:
        waits.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr(tidal_mod.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(tidal_mod.time, "sleep", sleep)
    tidal.route(
        "GET",
        "/searchResults",
        httpx.Response(200, json={"data": []}),
        httpx.Response(200, json={"data": []}),
    )
    api = tidal.api(min_interval=0.5)
    api._app_token = tidal_mod._Token("t", float("inf"))
    return api, clock, waits


def test_requests_are_paced_by_the_minimum_interval(
    tidal: Tidal, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, clock, waits = _paced_client(tidal, monkeypatch)
    api.search_tracks("a")  # the first request: nothing to wait for
    clock[0] += 0.1
    api.search_tracks("b")  # 0.1s later: waits the other 0.4s
    assert waits == [pytest.approx(0.4)]


def test_a_request_after_the_interval_does_not_wait(
    tidal: Tidal, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, clock, waits = _paced_client(tidal, monkeypatch)
    api.search_tracks("a")
    clock[0] += 1.0
    api.search_tracks("b")
    assert waits == []


def test_the_client_is_paced_by_default() -> None:
    api = TidalAPI("client-id", "client-secret")
    assert api._min_interval == tidal_mod.TIDAL_MIN_REQUEST_INTERVAL_SECONDS > 0


@pytest.mark.parametrize(
    ("value", "seconds"),
    [
        ("PT2M58S", 178.0),
        ("PT1H0M1.5S", 3601.5),
        ("P1DT1S", 86401.0),
        ("PT", None),
        ("P", None),
        ("2:58", None),
        (None, None),
        ("", None),
    ],
)
def test_durations(value: str | None, seconds: float | None) -> None:
    assert tidal_mod.duration_seconds(value) == seconds


def test_an_unreadable_retry_after_waits_two_seconds() -> None:
    assert (
        tidal_mod._retry_after(httpx.Response(429, headers={"Retry-After": "soon"}))
        == 2.0
    )
    assert (
        tidal_mod._retry_after(httpx.Response(429, headers={"Retry-After": "0"})) == 1.0
    )


def test_owned_playlists_carry_what_a_snapshot_records(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/playlists",
        httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": "p1",
                        "attributes": {
                            "name": "2026-12-12 Social",
                            "accessType": "PUBLIC",
                            "numberOfItems": 42,
                            "description": "Set from the night",
                            "lastModifiedAt": "2026-12-12T23:00:00Z",
                        },
                    },
                    {
                        "id": "p2",
                        "attributes": {
                            "name": "Draft",
                            "accessType": "UNLISTED",
                            "lastModifiedAt": "not a time",
                        },
                    },
                ],
                "links": {"next": "/playlists?page[cursor]=c2"},
            },
        ),
        httpx.Response(
            200, json={"data": [{"id": "p3", "attributes": {}}], "links": {}}
        ),
    )

    first, second, third = tidal.api(refresh_token="r").owned_playlists()

    assert first == TidalPlaylist(
        "p1",
        "2026-12-12 Social",
        public=True,
        tracks_total=42,
        last_modified_at=dt.datetime(2026, 12, 12, 23, 0, tzinfo=dt.UTC),
        description="Set from the night",
    )
    assert first.url == "https://tidal.com/playlist/p1"
    assert (second.public, second.tracks_total, second.last_modified_at) == (
        False,
        0,
        None,
    )
    assert third == TidalPlaylist("p3", "")


def test_get_playlist_reads_one_as_a_listing_gives_it(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/playlists/p1",
        httpx.Response(
            200,
            json={
                "data": {
                    "id": "p1",
                    "attributes": {
                        "name": "Social",
                        "description": "d",
                        "numberOfItems": 3,
                    },
                }
            },
        ),
    )
    assert tidal.api(refresh_token="r").get_playlist("p1") == TidalPlaylist(
        "p1", "Social", tracks_total=3, description="d"
    )


def test_update_playlist_description_changes_only_the_description(tidal: Tidal) -> None:
    tidal.route("PATCH", "/playlists/p1", httpx.Response(200))

    tidal.api(refresh_token="r").update_playlist_description("p1", "New")

    (patch,) = tidal.calls("PATCH", "/playlists/p1")
    assert _json(patch) == {
        "data": {
            "id": "p1",
            "type": "playlists",
            "attributes": {"description": "New"},
        }
    }


def test_update_playlist_description_raises_when_tidal_refuses(tidal: Tidal) -> None:
    tidal.route("PATCH", "/playlists/p1", httpx.Response(403))
    with pytest.raises(httpx.HTTPStatusError):
        tidal.api(refresh_token="r").update_playlist_description("p1", "New")


def test_owned_playlists_need_the_owners_token(tidal: Tidal) -> None:
    with pytest.raises(TidalUserTokenRequired):
        tidal.api().owned_playlists()


def test_user_id_is_the_signed_in_account(tidal: Tidal) -> None:
    tidal.route(
        "GET",
        "/users/me",
        httpx.Response(200, json={"data": {"id": "123456", "type": "users"}}),
    )

    assert tidal.api(refresh_token="r").user_id() == "123456"
    (call,) = tidal.calls("GET", "/users/me")
    assert call.headers["Accept"] == "application/vnd.api+json"
