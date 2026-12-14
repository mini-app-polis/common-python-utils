"""The track a catalog lookup is keyed on, built one way for plays and files.

A played track (a row of a VirtualDJ set export) and a library file (its
tags read into the same fields) name the same catalog entry only if both are
turned into an :class:`~mini_app_polis.api.contract.IngestTrack` the same
way: the API resolves ``POST /v1/catalog/lookup`` with the ingest's own
matching. :func:`build_ingest_tracks` builds the tracks of a set import;
:func:`ingest_track` builds the one track a file is looked up by, through
the very same code, so the two stay byte-for-byte identical.

A row is a dict of the export's fields as text: ``title``, ``artist``,
``remix``, ``label``, ``comment``, ``genre``, ``length`` (``mm:ss``),
``bpm``, ``year``, ``play_time`` (``hh:mm`` or ``hh:mm:ss``) and
``play_order``. Text is stripped and an empty field is None; a number or
time that does not parse is dropped and the row kept.
"""

from __future__ import annotations

import contextlib
import re
from collections.abc import Iterable, Mapping
from typing import Any

from mini_app_polis.api.contract import IngestTrack

__all__ = ["build_ingest_tracks", "ingest_track"]


def _parse_length_secs(value: str | None) -> int | None:
    """``mm:ss`` as seconds, or None."""
    if not value:
        return None
    s = str(value).strip()
    m = re.match(r"^(?P<mm>\d{1,3}):(?P<ss>\d{2})$", s)
    if not m:
        return None
    mm = int(m.group("mm"))
    ss = int(m.group("ss"))
    if ss >= 60:
        return None
    return mm * 60 + ss


def _parse_play_time(value: str | None) -> str | None:
    """``hh:mm`` or ``hh:mm:ss`` as given, or None."""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    if re.match(r"^\d{1,2}:\d{2}(:\d{2})?$", s):
        return s
    return None


def build_ingest_tracks(rows: Iterable[Mapping[str, Any]]) -> list[IngestTrack]:
    """The tracks of a ``POST /v1/ingest`` payload, from raw rows.

    A row without a title or an artist is not a track and is skipped. A row
    without a usable ``play_order`` is numbered by its place among the
    tracks kept.
    """
    out_tracks: list[IngestTrack] = []
    for t in rows:
        title = str(t.get("title") or "").strip()
        artist = str(t.get("artist") or "").strip()
        if not title or not artist:
            continue

        length_secs = _parse_length_secs(str(t.get("length") or "").strip())

        bpm_raw = str(t.get("bpm") or "").strip()
        try:
            bpm = float(bpm_raw) if bpm_raw else None
        except Exception:
            bpm = None

        year_raw = str(t.get("year") or "").strip()
        try:
            release_year = int(year_raw) if year_raw else None
        except Exception:
            release_year = None

        play_time = _parse_play_time(str(t.get("play_time") or "").strip())

        play_order = t.get("play_order")
        play_order_int = len(out_tracks) + 1
        if play_order is not None:
            with contextlib.suppress(Exception):
                play_order_int = int(play_order)

        out_tracks.append(
            IngestTrack.model_validate(
                {
                    "play_order": play_order_int,
                    "label": (str(t.get("label") or "").strip() or None),
                    "title": title,
                    "remix": (str(t.get("remix") or "").strip() or None),
                    "artist": artist,
                    "comment": (str(t.get("comment") or "").strip() or None),
                    "genre": (str(t.get("genre") or "").strip() or None),
                    "length_secs": length_secs,
                    "bpm": bpm,
                    "release_year": release_year,
                    "play_time": play_time,
                }
            )
        )

    return out_tracks


def ingest_track(row: Mapping[str, Any]) -> IngestTrack | None:
    """The track a catalog lookup is keyed on: ``row`` as a set import
    would send it, or None when it has no usable title or artist."""
    tracks = build_ingest_tracks([row])
    return tracks[0] if tracks else None
