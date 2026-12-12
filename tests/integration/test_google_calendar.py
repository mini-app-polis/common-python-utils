"""The calendar client against the real Google API client library.

``list_events`` is driven through googleapiclient's own request building,
with the HTTP answered by ``HttpMockSequence``, so the parameters it sends
are the ones the Calendar API reads. It runs in a fresh interpreter: the
unit suite replaces the Google libraries with stubs for the whole session,
and this must see the real ones. The live test reads the configured
calendar and runs only where its credentials are set.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap

import pytest

_SCRIPT = textwrap.dedent(
    """
    import json
    from datetime import UTC, datetime
    from urllib.parse import parse_qs, urlparse

    from googleapiclient.discovery import build
    from googleapiclient.http import HttpMockSequence

    from mini_app_polis.google import CalendarFacade

    def page(items, token=None):
        body = {"kind": "calendar#events", "items": items}
        if token:
            body["nextPageToken"] = token
        return json.dumps(body)

    http = HttpMockSequence([
        ({"status": "200"}, page([{
            "id": "a", "summary": "Social",
            "start": {"dateTime": "2026-12-12T19:30:00-06:00"},
            "end": {"dateTime": "2026-12-12T23:00:00-06:00"},
        }], token="p2")),
        ({"status": "200"}, page([{
            "id": "b", "summary": "Holiday",
            "start": {"date": "2026-12-25"}, "end": {"date": "2026-12-26"},
        }])),
    ])
    service = build("calendar", "v3", http=http, static_discovery=True)
    start = datetime(2026, 12, 1, tzinfo=UTC)
    end = datetime(2027, 1, 1, tzinfo=UTC)
    events = CalendarFacade(service, "owner@example.com").list_events(start, end)
    first, second = (urlparse(uri) for uri, *_ in http.request_sequence)
    print(json.dumps({
        "events": [[e.id, e.all_day] for e in events],
        "path": first.path,
        "query": parse_qs(first.query),
        "second": parse_qs(second.query),
        "start": start.isoformat(),
    }))
    """
)


def test_events_are_listed_through_the_real_client_library() -> None:
    pytest.importorskip("googleapiclient.discovery")
    out = subprocess.run(
        [sys.executable, "-c", _SCRIPT], capture_output=True, text=True, check=True
    )
    result = json.loads(out.stdout.strip().splitlines()[-1])

    assert result["events"] == [["a", False], ["b", True]]
    assert result["path"].endswith("/calendars/owner%40example.com/events")
    assert result["query"]["singleEvents"] == ["true"]
    assert result["query"]["orderBy"] == ["startTime"]
    assert result["query"]["timeMin"] == [result["start"]]
    assert result["second"]["pageToken"] == ["p2"]


@pytest.mark.skipif(
    not (
        os.environ.get("GOOGLE_CREDENTIALS_JSON")
        and os.environ.get("GOOGLE_CALENDAR_ID")
    ),
    reason="needs GOOGLE_CREDENTIALS_JSON and GOOGLE_CALENDAR_ID",
)
def test_the_configured_calendar_can_be_read() -> None:
    code = (
        "from datetime import UTC, datetime, timedelta\n"
        "from mini_app_polis.google import CalendarFacade\n"
        "now = datetime.now(UTC)\n"
        "events = CalendarFacade.from_env().list_events(now, now + timedelta(days=30))\n"
        "assert all(e.id for e in events)\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
