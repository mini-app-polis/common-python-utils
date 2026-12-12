"""mini_app_polis.google

This package is the single, stable interface layer for Google APIs used across
your projects.

External code should only import :class:`~mini_app_polis.google.GoogleAPI`:

    from mini_app_polis.google import GoogleAPI

    g = GoogleAPI.from_env()
    rows = g.sheets.read_values(spreadsheet_id, "Sheet1!A1:C10")

The calendar is read on its own, with a read-only scope:
:class:`~mini_app_polis.google.CalendarFacade` (see ``calendar.py``).
"""

from .calendar import CalendarEvent, CalendarFacade, CalendarNotConfigured
from .google import GoogleAPI

__all__ = ["CalendarEvent", "CalendarFacade", "CalendarNotConfigured", "GoogleAPI"]
