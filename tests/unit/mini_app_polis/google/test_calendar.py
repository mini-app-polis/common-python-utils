"""The calendar client: read-only, configured, paged, and plain values out."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from mini_app_polis.google import calendar as calendar_mod
from mini_app_polis.google._retry import RetryConfig
from mini_app_polis.google.calendar import (
    CALENDAR_READONLY_SCOPE,
    CalendarEvent,
    CalendarFacade,
    CalendarNotConfigured,
)

START = datetime(2026, 12, 1, tzinfo=UTC)
END = datetime(2027, 1, 1, tzinfo=UTC)


class _Request:
    def __init__(self, answer: dict) -> None:
        self._answer = answer

    def execute(self) -> dict:
        return self._answer


class _Events:
    def __init__(self, pages: list[dict]) -> None:
        self.pages = pages
        self.calls: list[dict] = []

    def list(self, **params) -> _Request:
        self.calls.append(params)
        return _Request(self.pages[len(self.calls) - 1])


class _Service:
    def __init__(self, pages: list[dict]) -> None:
        self._events = _Events(pages)

    def events(self) -> _Events:
        return self._events


def _facade(pages: list[dict]) -> tuple[CalendarFacade, _Events]:
    service = _Service(pages)
    return CalendarFacade(service, "cal-1", retry=RetryConfig(max_retries=1)), (
        service._events
    )


def test_timed_and_all_day_events_become_plain_values() -> None:
    facade, _ = _facade(
        [
            {
                "items": [
                    {
                        "id": "e1",
                        "summary": "Social at the studio",
                        "location": "The Studio",
                        "start": {"dateTime": "2026-12-12T19:30:00-06:00"},
                        "end": {"dateTime": "2026-12-12T23:00:00-06:00"},
                    },
                    {
                        "id": "e2",
                        "summary": "Holiday",
                        "start": {"date": "2026-12-25"},
                        "end": {"date": "2026-12-26"},
                    },
                ]
            }
        ]
    )
    timed, all_day = facade.list_events(START, END)
    assert timed == CalendarEvent(
        id="e1",
        summary="Social at the studio",
        start=datetime(2026, 12, 12, 19, 30, tzinfo=timezone(timedelta(hours=-6))),
        end=datetime(2026, 12, 12, 23, 0, tzinfo=timezone(timedelta(hours=-6))),
        all_day=False,
        location="The Studio",
        description=None,
    )
    assert all_day.all_day is True
    assert all_day.start == date(2026, 12, 25)


def test_the_request_asks_for_single_occurrences_in_the_range() -> None:
    facade, events = _facade([{"items": []}])
    assert facade.list_events(START, END, query="social") == []
    (params,) = events.calls
    assert params == {
        "calendarId": "cal-1",
        "timeMin": START.isoformat(),
        "timeMax": END.isoformat(),
        "singleEvents": True,
        "orderBy": "startTime",
        "maxResults": calendar_mod.PAGE_SIZE,
        "q": "social",
    }


def test_every_page_is_read() -> None:
    item = {"start": {"date": "2026-12-01"}, "end": {"date": "2026-12-02"}}
    facade, events = _facade(
        [
            {"items": [{**item, "id": "a"}], "nextPageToken": "p2"},
            {"items": [{**item, "id": "b"}]},
        ]
    )
    assert [e.id for e in facade.list_events(START, END)] == ["a", "b"]
    assert "pageToken" not in events.calls[0]
    assert events.calls[1]["pageToken"] == "p2"


def test_cancelled_occurrences_are_left_out() -> None:
    item = {"start": {"date": "2026-12-01"}, "end": {"date": "2026-12-02"}}
    facade, _ = _facade(
        [{"items": [{**item, "id": "a", "status": "cancelled"}, {**item, "id": "b"}]}]
    )
    assert [e.id for e in facade.list_events(START, END)] == ["b"]


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (datetime(2026, 12, 1), END),
        (START, datetime(2027, 1, 1)),
        (END, START),
    ],
)
def test_a_range_must_be_aware_and_forward(start: datetime, end: datetime) -> None:
    facade, events = _facade([])
    with pytest.raises(ValueError):
        facade.list_events(start, end)
    assert events.calls == []


def test_from_env_reads_the_calendar_id_and_asks_only_to_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GOOGLE_CALENDAR_ID", "owner@example.com")
    monkeypatch.setenv("GOOGLE_CREDENTIALS_JSON", '{"client_email": "sa@x"}')
    facade = CalendarFacade.from_env()
    assert facade.calendar_id == "owner@example.com"
    service = facade._service
    assert service["serviceName"] == "calendar"
    assert service["credentials"].payload["scopes"] == [CALENDAR_READONLY_SCOPE]


def test_an_explicit_calendar_id_wins_over_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GOOGLE_CALENDAR_ID", "from-env")
    monkeypatch.setenv("GOOGLE_CREDENTIALS_JSON", "{}")
    assert CalendarFacade.from_env(calendar_id="given").calendar_id == "given"


def test_no_calendar_id_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_CALENDAR_ID", raising=False)
    with pytest.raises(CalendarNotConfigured, match="GOOGLE_CALENDAR_ID"):
        CalendarFacade.from_env()
    with pytest.raises(CalendarNotConfigured):
        CalendarFacade(object(), "")
