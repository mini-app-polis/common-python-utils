"""Read events from one Google Calendar, read-only.

The calendar is the owner's, shared with the fleet's service account; which
one is configuration (``GOOGLE_CALENDAR_ID``), never code. The credentials
are the service account's usual ones (``GOOGLE_CREDENTIALS_JSON``), asked
for with the read-only calendar scope alone, so nothing built on this can
change a calendar.

    from mini_app_polis.google import CalendarFacade

    calendar = CalendarFacade.from_env()
    events = calendar.list_events(start, end)

Recurring events come back as their single occurrences, ordered by start.
An all-day event's ``start`` and ``end`` are dates; a timed event's are
timezone-aware datetimes.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, datetime
from functools import partial
from typing import Any

from ._auth import AuthConfig, build_calendar_service, load_credentials
from ._retry import RetryConfig, execute_with_retry

#: The only scope the calendar client asks for.
CALENDAR_READONLY_SCOPE = "https://www.googleapis.com/auth/calendar.readonly"

#: Where the calendar's id is configured.
CALENDAR_ID_ENV = "GOOGLE_CALENDAR_ID"

#: Events per page; the API's own maximum is 2500.
PAGE_SIZE = 250


class CalendarNotConfigured(RuntimeError):
    """No calendar id was given and ``GOOGLE_CALENDAR_ID`` is unset."""


@dataclass(frozen=True)
class CalendarEvent:
    """One occurrence of an event."""

    id: str
    summary: str
    start: datetime | date
    end: datetime | date
    all_day: bool
    location: str | None = None
    description: str | None = None


def _when(value: dict[str, Any]) -> tuple[datetime | date, bool]:
    """An event time: a datetime, or a date for an all-day event."""
    if value.get("dateTime"):
        return datetime.fromisoformat(value["dateTime"]), False
    return date.fromisoformat(value["date"]), True


def _event(item: dict[str, Any]) -> CalendarEvent:
    start, all_day = _when(item.get("start") or {})
    end, _ = _when(item.get("end") or {})
    return CalendarEvent(
        id=item.get("id", ""),
        summary=item.get("summary", ""),
        start=start,
        end=end,
        all_day=all_day,
        location=item.get("location") or None,
        description=item.get("description") or None,
    )


class CalendarFacade:
    """Lists events from one calendar."""

    def __init__(
        self, service: Any, calendar_id: str, retry: RetryConfig | None = None
    ):
        if not calendar_id:
            raise CalendarNotConfigured("a calendar id is required")
        self._service = service
        self._calendar_id = calendar_id
        self._retry = retry or RetryConfig()

    @classmethod
    def from_env(
        cls,
        *,
        calendar_id: str | None = None,
        auth: AuthConfig | None = None,
        retry: RetryConfig | None = None,
    ) -> CalendarFacade:
        """The calendar ``GOOGLE_CALENDAR_ID`` names, as the service account.

        ``auth`` says where the credentials come from; its scopes are
        replaced with the read-only calendar scope whatever they were.
        """
        calendar_id = (calendar_id or os.environ.get(CALENDAR_ID_ENV) or "").strip()
        if not calendar_id:
            raise CalendarNotConfigured(f"set {CALENDAR_ID_ENV} to the calendar's id")
        base = auth or AuthConfig()
        creds = load_credentials(
            AuthConfig(
                scopes=(CALENDAR_READONLY_SCOPE,),
                credentials_json_env=base.credentials_json_env,
                credentials_file=base.credentials_file,
            )
        )
        return cls(build_calendar_service(creds), calendar_id, retry=retry)

    @property
    def calendar_id(self) -> str:
        """The calendar this reads."""
        return self._calendar_id

    def list_events(
        self, start: datetime, end: datetime, *, query: str | None = None
    ) -> list[CalendarEvent]:
        """Events overlapping ``[start, end)``, ordered by start.

        ``start`` and ``end`` must be timezone-aware. ``query`` is the API's
        free-text search over an event's summary, description and location.
        Cancelled occurrences are left out.
        """
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("start and end must be timezone-aware")
        if end <= start:
            raise ValueError("end must be after start")

        def _call(page_token: str | None) -> dict[str, Any]:
            params: dict[str, Any] = {
                "calendarId": self._calendar_id,
                "timeMin": start.isoformat(),
                "timeMax": end.isoformat(),
                "singleEvents": True,
                "orderBy": "startTime",
                "maxResults": PAGE_SIZE,
            }
            if query:
                params["q"] = query
            if page_token:
                params["pageToken"] = page_token
            return self._service.events().list(**params).execute()

        events: list[CalendarEvent] = []
        page_token: str | None = None
        while True:
            result = execute_with_retry(
                partial(_call, page_token),
                context=f"listing events in calendar {self._calendar_id}",
                retry=self._retry,
            )
            for item in result.get("items", []):
                if item.get("status") == "cancelled":
                    continue
                events.append(_event(item))
            page_token = result.get("nextPageToken")
            if not page_token:
                return events
