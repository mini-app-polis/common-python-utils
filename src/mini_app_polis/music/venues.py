"""Venue and event names: one name for each, however it was written.

A venue or event reaches the fleet in more than one form: a set file named
"GNDC" or "TCRebels", a calendar location "Triune Masonic Temple", a
SwingStation event "Grand National Dance Championship". The API keeps an
alias list (``GET /v1/venues/aliases``): each alias, and the name it stands
for. :class:`VenueAliases` turns any form into that name, the same way
wherever it is asked.

Names are compared by :func:`venue_key`, so case, spaces and punctuation
never make two names differ. A name that begins with an alias and goes on
("DCSX Saturday", "NEDF Friday Night") keeps the rest after the full name.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any


def venue_key(name: str) -> str:
    """A venue or event name as names are compared: letters and digits only,
    case ignored."""
    return re.sub(r"[^0-9a-z]", "", (name or "").casefold())


class VenueAliases:
    """Resolves venue and event names through an alias list.

    Build it from ``(alias, venue)`` pairs, or from the API's alias items
    (anything with ``alias`` and ``venue`` attributes) with
    :meth:`from_items`. An empty list resolves every name to itself.
    """

    def __init__(self, pairs: Iterable[tuple[str, str]] = ()) -> None:
        self._names: dict[str, str] = {}
        for alias, venue in pairs:
            key = venue_key(alias)
            if key and venue.strip():
                self._names[key] = venue.strip()

    @classmethod
    def from_items(cls, items: Iterable[Any]) -> VenueAliases:
        """From items with ``alias`` and ``venue``, such as the API's
        :class:`~mini_app_polis.api.contract.VenueAlias`."""
        return cls((item.alias, item.venue) for item in items)

    def __len__(self) -> int:
        return len(self._names)

    def resolve(self, name: str) -> str:
        """The name ``name`` stands for, trimmed.

        A whole name that is an alias gives its venue. Otherwise the longest
        run of leading words that is an alias gives its venue, followed by
        the words after it. A name no alias covers is returned as given.
        """
        given = (name or "").strip()
        whole = self._names.get(venue_key(given))
        if whole is not None:
            return whole
        words = given.split()
        for n in range(len(words) - 1, 0, -1):
            venue = self._names.get(venue_key(" ".join(words[:n])))
            if venue is not None:
                return f"{venue} {' '.join(words[n:])}"
        return given

    def same(self, a: str, b: str) -> bool:
        """Whether two names are one venue or event, once resolved."""
        key = venue_key(self.resolve(a))
        return bool(key) and key == venue_key(self.resolve(b))
