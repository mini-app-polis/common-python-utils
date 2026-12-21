"""mini_app_polis.swingstation over a mock transport: no network."""

from __future__ import annotations

import datetime as dt
import json
from typing import Any

import httpx
import pytest

from mini_app_polis.swingstation import (
    NewEvent,
    PublishedSet,
    SocialSet,
    SwingStationAPI,
    SwingStationDailyLimit,
    SwingStationError,
    missing_swingstation_key,
)
from mini_app_polis.swingstation import swingstation as ss_mod


class Station:
    """Canned answers per (method, path), in order, and every request made."""

    def __init__(self) -> None:
        self.routes: dict[tuple[str, str], list[httpx.Response]] = {}
        self.requests: list[httpx.Request] = []

    def route(self, method: str, path: str, *responses: httpx.Response) -> None:
        self.routes.setdefault((method, path), []).extend(responses)

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path.removeprefix("/api/v1")
        queue = self.routes.get((request.method, path))
        if not queue:
            raise AssertionError(f"unexpected {request.method} {path}")
        return queue.pop(0) if len(queue) > 1 else queue[0]

    def api(self) -> SwingStationAPI:
        return SwingStationAPI(
            "ss_live_test",
            http=httpx.Client(transport=httpx.MockTransport(self.handler)),
        )


@pytest.fixture
def station() -> Station:
    return Station()


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    slept: list[float] = []
    monkeypatch.setattr(ss_mod.time, "sleep", slept.append)
    return slept


def _error(status: int, code: str, **details: Any) -> httpx.Response:
    return httpx.Response(
        status, json={"error": {"code": code, "message": code, "details": details}}
    )


SOCIAL = SocialSet(
    spotify_url="https://open.spotify.com/playlist/p1",
    date=dt.date(2026, 12, 12),
    start_time=dt.time(20, 30),
    event_id="ev1",
)


def test_from_env_needs_the_key(monkeypatch) -> None:
    monkeypatch.delenv("SWINGSTATION_API_KEY", raising=False)
    assert missing_swingstation_key() == ["SWINGSTATION_API_KEY"]
    assert SwingStationAPI.from_env() is None
    monkeypatch.setenv("SWINGSTATION_API_KEY", " ss_live_x ")
    assert missing_swingstation_key() == []
    assert SwingStationAPI.from_env() is not None


def test_find_event_matches_the_name_ignoring_case(station: Station) -> None:
    station.route(
        "GET",
        "/events",
        httpx.Response(
            200,
            json={
                "events": [
                    {
                        "id": "e1",
                        "name": "TC Rebels",
                        "type": "local event",
                        "city": "Saint Paul",
                        "country": "US",
                    },
                    {"name": "no id"},
                ]
            },
        ),
    )
    api = station.api()

    found = api.find_event("  tc rebels ")

    assert found is not None and (found.id, found.city) == ("e1", "Saint Paul")
    assert api.find_event("Other") is None
    assert station.requests[0].headers["Authorization"] == "Bearer ss_live_test"


def test_a_social_is_sent_with_its_event_day_and_start_time(station: Station) -> None:
    station.route(
        "POST",
        "/sets",
        httpx.Response(
            201,
            json={
                "event": {"id": "ev1", "new": False},
                "kind": "social",
                "sets": [
                    {
                        "id": "s1",
                        "url": "https://www.swingstation.app/s/s1",
                        "track_count": 30,
                    }
                ],
                "skipped": [{"reason": "added_by_someone_else"}],
            },
        ),
    )

    result = station.api().publish_social(SOCIAL, replace=True)

    sent = json.loads(station.requests[0].content)
    assert sent == {
        "spotify_url": "https://open.spotify.com/playlist/p1",
        "date": "2026-12-12",
        "start_time": "20:30",
        "event_id": "ev1",
        "replace": True,
    }
    assert "dry_run" not in station.requests[0].url.params
    assert result.sets == [PublishedSet("s1", "https://www.swingstation.app/s/s1", 30)]
    assert (result.event_id, result.event_new, len(result.skipped)) == ("ev1", False, 1)


def test_a_dry_run_and_a_new_event(station: Station) -> None:
    station.route("POST", "/sets", httpx.Response(200, json={"event": {"new": True}}))
    social = SocialSet(
        spotify_url="https://open.spotify.com/playlist/p1",
        date=dt.date(2026, 12, 12),
        start_time=dt.time(9, 5),
        new_event=NewEvent(name="New Social", city="Saint Paul"),
        name="Night one",
        co_djs=("Someone",),
    )

    result = station.api().publish_social(social, dry_run=True)

    request = station.requests[0]
    assert request.url.params["dry_run"] == "true"
    sent = json.loads(request.content)
    assert sent["start_time"] == "09:05"
    assert sent["new_event"] == {
        "name": "New Social",
        "type": "local event",
        "city": "Saint Paul",
        "country": "US",
    }
    assert (sent["name"], sent["co_djs"]) == ("Night one", ["Someone"])
    assert "replace" not in sent
    assert result.dry_run and result.event_new and result.sets == []


@pytest.mark.parametrize(
    "event", [{}, {"event_id": "e", "new_event": NewEvent("n", "c")}]
)
def test_a_set_needs_exactly_one_event(event) -> None:
    social = SocialSet(
        spotify_url="u", date=dt.date(2026, 1, 1), start_time=dt.time(17), **event
    )
    with pytest.raises(ValueError):
        social.body(replace=False)


def test_already_uploaded_returns_the_existing_sets(station: Station) -> None:
    station.route(
        "POST",
        "/sets",
        _error(409, "already_uploaded", sets=[{"id": "s0", "url": "u0"}]),
    )

    result = station.api().publish_social(SOCIAL)

    assert result.already_uploaded
    assert result.sets == [PublishedSet("s0", "u0", None)]


def test_rate_limited_waits_its_seconds_then_retries(
    station: Station, no_sleep: list[float]
) -> None:
    station.route(
        "GET",
        "/stats",
        _error(429, "rate_limited", retry_after_seconds=8),
        httpx.Response(200, json={"totals": {"plays": 3}}),
    )

    stats = station.api().stats(
        date_from=dt.date(2026, 12, 1), date_to=dt.date(2026, 12, 15), set_id="s1"
    )

    assert stats == {"totals": {"plays": 3}}
    assert no_sleep == [8.0]
    assert dict(station.requests[-1].url.params) == {
        "from": "2026-12-01",
        "to": "2026-12-15",
        "set_id": "s1",
    }


def test_a_rate_limit_without_seconds_is_not_waited_out(
    station: Station, no_sleep: list[float]
) -> None:
    """No wait given is taken as a long one: past the cap, so it fails fast."""
    station.route(
        "GET",
        "/events",
        httpx.Response(429, json={"error": {"code": "rate_limited"}}),
        httpx.Response(200, json={"events": []}),
    )
    with pytest.raises(SwingStationError):
        station.api().events()
    assert no_sleep == []
    assert len(station.requests) == 1


def test_a_rate_limit_longer_than_the_cap_fails_fast(
    station: Station, no_sleep: list[float]
) -> None:
    """60 requests an hour: a limit can ask for most of an hour."""
    station.route(
        "GET",
        "/events",
        _error(429, "rate_limited", retry_after_seconds=1800),
        httpx.Response(200, json={"events": []}),
    )
    with pytest.raises(SwingStationError):
        station.api().events()
    assert no_sleep == []
    assert len(station.requests) == 1


def test_the_daily_limit_raises_with_its_retry_time(
    station: Station, no_sleep: list[float]
) -> None:
    station.route(
        "POST", "/sets", _error(429, "daily_limit", retry_at="2026-12-16T03:00:00Z")
    )

    with pytest.raises(SwingStationDailyLimit) as exc:
        station.api().publish_social(SOCIAL)

    assert exc.value.retry_at == dt.datetime(2026, 12, 16, 3, tzinfo=dt.UTC)
    assert no_sleep == []
    assert SwingStationDailyLimit(429, "daily_limit", "", {}).retry_at is None


def test_a_503_backs_off_and_gives_up_after_three(
    station: Station, no_sleep: list[float]
) -> None:
    station.route("GET", "/events", _error(503, "spotify_busy"))

    with pytest.raises(SwingStationError) as exc:
        station.api().events()

    assert (exc.value.status, exc.value.code) == (503, "spotify_busy")
    assert no_sleep == [2.0, 4.0]


def test_a_refusal_carries_its_code_and_details(station: Station) -> None:
    station.route("POST", "/sets", _error(422, "spotify_unreadable", playlist="p1"))
    with pytest.raises(SwingStationError) as exc:
        station.api().publish_social(SOCIAL)
    assert exc.value.code == "spotify_unreadable"
    assert exc.value.details == {"playlist": "p1"}


def test_an_unreadable_error_body_is_unknown(station: Station) -> None:
    station.route("GET", "/events", httpx.Response(500, text="oops"))
    with pytest.raises(SwingStationError) as exc:
        station.api().events()
    assert (exc.value.status, exc.value.code) == (500, "unknown")


def test_timeouts_are_retried_then_raised(
    station: Station, no_sleep: list[float]
) -> None:
    def timeout(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    api = SwingStationAPI(
        "k", http=httpx.Client(transport=httpx.MockTransport(timeout))
    )
    with pytest.raises(httpx.ReadTimeout):
        api.events()
    assert no_sleep == [2.0, 4.0]
