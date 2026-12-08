"""Song lists a DJ brings from their DJ software, read into title and artist.

A DJ plans a set in their own software and hands deejaytools the plan as an
exported playlist or as rows pasted from it. :func:`parse_playlist` turns that
text into one :class:`PlaylistEntry` per song, and lists every line it could
not read as :class:`UnreadableLine`, so nothing is dropped without a word.

Formats (:data:`PlaylistFormat`), detected from the text and the file name
unless the caller names one:

- ``vdj_m3u``: a VirtualDJ playlist export. Each song is an ``#EXTVDJ:`` line
  of XML-like tags (``<artist>``, ``<title>``, ``<remix>`` …) followed by the
  file's path. Playlist exports carry no play times, so this does not go
  through :meth:`~mini_app_polis.vdj.m3u.m3u.ParseFacade.parse_m3u_lines`,
  which is built for dated history files and skips entries without one; it
  reads the tags with the same
  :meth:`~mini_app_polis.vdj.m3u.m3u.ParseFacade.extract_tag_value`.
- ``m3u``: any other ``.m3u``/``.m3u8``. ``#EXTINF:<length>,Artist - Title``
  when present, otherwise the file name of each path line.
- ``csv``: a delimited export with a header row naming the title and artist
  columns (VirtualDJ's starts with an Excel ``sep=,`` line, skipped; djay
  Pro's names the file in a ``URL`` column as a ``file://`` URL).
- ``tsv``: rows copied from DJ software, tab-separated. With a header row the
  columns are found by name; without one the first two cells are read as
  title then artist, and the person importing can swap them.
- ``text``: one song per line, ``Title - Artist`` or ``Title by Artist``.
  Nothing in the line labels the two, so a note says how they were read and
  the person importing can swap them.

``#EXTINF`` labels and file names are ``Artist - Title``, as DJ software and
music stores write them.

Entries are never deduplicated: a list can hold the same song twice, and each
is the DJ's own entry. Placeholder entries (VirtualDJ's ``---SILENCE---``)
are counted in :attr:`ParsedPlaylist.skipped`, not returned as songs.

A song's ``file://`` URL is read as the local path it names, so the same
file is the same path whichever way the software wrote it.

Pure: no I/O, no network.
"""

from __future__ import annotations

import csv
import html
import io
import re
from pathlib import PurePosixPath, PureWindowsPath
from typing import Literal, get_args
from urllib.parse import unquote, urlsplit

from pydantic import BaseModel, ConfigDict

from mini_app_polis.vdj.m3u.m3u import ParseFacade

PlaylistFormat = Literal["vdj_m3u", "m3u", "csv", "tsv", "text"]

#: Every format :func:`parse_playlist` reads.
PLAYLIST_FORMATS: tuple[str, ...] = get_args(PlaylistFormat)

#: Header names (case and spacing ignored) read as each column.
TITLE_HEADERS = ("title", "song", "song title", "track", "track title", "name")
ARTIST_HEADERS = ("artist", "artists", "song artist", "performer")
REMIX_HEADERS = ("remix", "mix", "version")
PATH_HEADERS = (
    "location",
    "path",
    "file",
    "filepath",
    "file path",
    "filename",
    "url",
)

_DASH_SPLIT = re.compile(r"\s+[-–—]\s+")
_BY_SPLIT = re.compile(r"\s+by\s+", re.IGNORECASE)
_WINDOWS_DRIVE = re.compile(r"^/[A-Za-z]:[/\\]")
_LEADING_NUMBER = re.compile(r"^\s*\d{1,3}\s*(?:[.)]\s+|\s+[-–—]\s+|\s+)")
#: A numbered list's "1." or "1)" before a line of text.
_LIST_NUMBER = re.compile(r"^\s*\d{1,3}[.)]\s+")
_ONLY_DASHES = re.compile(r"^[\s\-–—]*$")
_SILENCE = re.compile(r"^[\s\-–—]*silence[\s\-–—]*$", re.IGNORECASE)
_SEP_LINE = re.compile(r"^sep=(.)\s*$", re.IGNORECASE)
_AUDIO_EXTENSIONS = (".mp3", ".m4a", ".wav", ".flac", ".aiff", ".aif", ".ogg", ".aac")


class _Frozen(BaseModel):
    """Immutable, and refuses fields it does not declare."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class PlaylistEntry(_Frozen):
    """One song read from the list.

    ``line`` is the 1-based line its main text starts on, and ``raw`` that
    text as the DJ's software wrote it. ``path`` is the song file's path when
    the format carries one (VirtualDJ ``.m3u``, a CSV location column).
    """

    line: int
    raw: str
    title: str
    artist: str
    remix: str = ""
    path: str = ""


class UnreadableLine(_Frozen):
    """A line that looked like a song but gave no title, and why."""

    line: int
    text: str
    reason: str


class ParsedPlaylist(_Frozen):
    """What :func:`parse_playlist` read: the songs, in order, and the rest."""

    format: PlaylistFormat
    entries: tuple[PlaylistEntry, ...] = ()
    unreadable: tuple[UnreadableLine, ...] = ()
    skipped: int = 0
    """Placeholder entries left out (silence, dash-only rows)."""
    notes: tuple[str, ...] = ()
    """Remarks for the person importing, such as a guessed column order."""


def _entry(
    line: int, raw: str, title: str, artist: str, remix: str = "", path: str = ""
) -> PlaylistEntry:
    return PlaylistEntry(
        line=line, raw=raw, title=title, artist=artist, remix=remix, path=path
    )


def _unread(line: int, text: str, reason: str) -> UnreadableLine:
    return UnreadableLine(line=line, text=text, reason=reason)


def _parsed(
    format: PlaylistFormat,
    entries: tuple[PlaylistEntry, ...] = (),
    unreadable: tuple[UnreadableLine, ...] = (),
    skipped: int = 0,
    notes: tuple[str, ...] = (),
) -> ParsedPlaylist:
    return ParsedPlaylist(
        format=format,
        entries=entries,
        unreadable=unreadable,
        skipped=skipped,
        notes=notes,
    )


def parse_playlist(
    text: str,
    *,
    format: PlaylistFormat | None = None,
    filename: str | None = None,
) -> ParsedPlaylist:
    """Read ``text`` as a song list.

    ``format`` forces a format; otherwise :func:`detect_format` picks one
    from the text and ``filename``. Never raises for content: anything it
    cannot read is in :attr:`ParsedPlaylist.unreadable`.
    """
    if format is not None and format not in PLAYLIST_FORMATS:
        raise ValueError(f"unknown playlist format: {format!r}")
    text = _clean(text)
    chosen = format or detect_format(text, filename=filename)
    reader = {
        "vdj_m3u": _parse_vdj_m3u,
        "m3u": _parse_m3u,
        "csv": _parse_csv,
        "tsv": _parse_tsv,
        "text": _parse_text,
    }[chosen]
    return reader(text)


def detect_format(text: str, *, filename: str | None = None) -> PlaylistFormat:
    """The format ``text`` is most likely in, from its content first and its
    file name second."""
    text = _clean(text)
    lines = [line for line in text.splitlines() if line.strip()]
    name = (filename or "").lower()
    if any(line.lstrip().lower().startswith("#extvdj:") for line in lines):
        return "vdj_m3u"
    if (
        name.endswith((".m3u", ".m3u8"))
        or (lines and lines[0].strip().upper() == "#EXTM3U")
        or any(line.lstrip().upper().startswith("#EXTINF") for line in lines)
    ):
        return "m3u"
    if lines and _SEP_LINE.match(lines[0].strip()):
        return "csv"
    if name.endswith((".csv", ".tsv")):
        return "tsv" if name.endswith(".tsv") else "csv"
    tabbed = [line for line in lines if "\t" in line]
    if lines and len(tabbed) >= max(1, len(lines) // 2):
        return "tsv"
    if lines and _header_columns(_split_csv_line(lines[0])) is not None:
        return "csv"
    return "text"


# ── formats ─────────────────────────────────────────────────────────────────


def _parse_vdj_m3u(text: str) -> ParsedPlaylist:
    lines = text.splitlines()
    entries: list[PlaylistEntry] = []
    unreadable: list[UnreadableLine] = []
    skipped = 0
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped.lower().startswith("#extvdj:"):
            continue
        title = _tag(stripped, "title")
        artist = _tag(stripped, "artist")
        remix = _tag(stripped, "remix")
        path = _next_path(lines, index)
        if _is_placeholder(title, artist):
            skipped += 1
            continue
        if not title:
            if path:
                fallback = _from_filename(path)
                if fallback is not None:
                    entries.append(
                        _entry(
                            line=index + 1,
                            raw=stripped,
                            title=fallback[0],
                            artist=artist or fallback[1],
                            remix=_none_dash(remix),
                            path=path,
                        )
                    )
                    continue
            unreadable.append(_unread(index + 1, stripped, "no title tag"))
            continue
        entries.append(
            _entry(
                line=index + 1,
                raw=stripped,
                title=title,
                artist=_none_dash(artist),
                remix=_none_dash(remix),
                path=path,
            )
        )
    return _parsed("vdj_m3u", tuple(entries), tuple(unreadable), skipped)


def _parse_m3u(text: str) -> ParsedPlaylist:
    lines = text.splitlines()
    entries: list[PlaylistEntry] = []
    unreadable: list[UnreadableLine] = []
    skipped = 0
    pending: tuple[int, str] | None = None  # (line index, #EXTINF text)
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        upper = stripped.upper()
        if upper.startswith("#EXTINF"):
            pending = (index, stripped)
            continue
        if stripped.startswith("#"):
            continue
        path = _local_path(stripped)
        if pending is not None:
            info_index, info = pending
            pending = None
            label = info.split(",", 1)[1].strip() if "," in info else ""
            pair = _split_artist_title(label) if label else None
            if pair is not None:
                artist, title = pair
                if _is_placeholder(title, artist):
                    skipped += 1
                    continue
                entries.append(_entry(info_index + 1, info, title, artist, path=path))
                continue
            if label and not _ONLY_DASHES.match(label):
                if _is_placeholder(label, ""):
                    skipped += 1
                    continue
                entries.append(_entry(info_index + 1, info, label, "", path=path))
                continue
        fallback = _from_filename(path)
        if fallback is None:
            unreadable.append(_unread(index + 1, stripped, "no song name in path"))
            continue
        title, artist = fallback
        if _is_placeholder(title, artist):
            skipped += 1
            continue
        entries.append(_entry(index + 1, stripped, title, artist, path=path))
    if pending is not None:
        info_index, info = pending
        label = info.split(",", 1)[1].strip() if "," in info else ""
        pair = _split_artist_title(label) if label else None
        if pair is not None:
            entries.append(_entry(info_index + 1, info, pair[1], pair[0]))
        else:
            unreadable.append(_unread(info_index + 1, info, "no song after #EXTINF"))
    return _parsed("m3u", tuple(entries), tuple(unreadable), skipped)


def _parse_csv(text: str) -> ParsedPlaylist:
    lines = text.splitlines()
    start = 0
    delimiter: str | None = None
    while start < len(lines) and not lines[start].strip():
        start += 1
    if start < len(lines):
        sep = _SEP_LINE.match(lines[start].strip())
        if sep:
            delimiter = sep.group(1)
            start += 1
    body = "\n".join(lines[start:])
    if delimiter is None:
        delimiter = _sniff_delimiter(body)
    return _parse_delimited(body, delimiter, "csv", first_line=start + 1)


def _parse_tsv(text: str) -> ParsedPlaylist:
    return _parse_delimited(text, "\t", "tsv", first_line=1)


def _parse_delimited(
    body: str, delimiter: str, fmt: PlaylistFormat, *, first_line: int
) -> ParsedPlaylist:
    rows = list(csv.reader(io.StringIO(body), delimiter=delimiter))
    raw_lines = body.splitlines()
    entries: list[PlaylistEntry] = []
    unreadable: list[UnreadableLine] = []
    notes: list[str] = []
    skipped = 0
    header_index = next(
        (i for i, row in enumerate(rows) if any(c.strip() for c in row)), None
    )
    if header_index is None:
        return _parsed(fmt)
    columns = _header_columns(rows[header_index])
    data_start = header_index + 1
    if columns is None:
        if fmt == "csv":
            return _parsed(
                fmt,
                unreadable=tuple(
                    _unread(
                        first_line + i,
                        _raw_line(raw_lines, i),
                        "no title and artist columns in the header row",
                    )
                    for i, row in enumerate(rows)
                    if any(c.strip() for c in row)
                ),
            )
        columns = {"title": 0, "artist": 1}
        data_start = header_index
        notes.append(
            "No header row: read the first column as title and the second as artist."
        )
    for i in range(data_start, len(rows)):
        row = rows[i]
        if not any(cell.strip() for cell in row):
            continue
        title = _cell(row, columns.get("title"))
        artist = _cell(row, columns.get("artist"))
        remix = _cell(row, columns.get("remix"))
        path = _local_path(_cell(row, columns.get("path")))
        raw = _raw_line(raw_lines, i)
        if _is_placeholder(title, artist):
            skipped += 1
            continue
        if not title:
            unreadable.append(_unread(first_line + i, raw, "no title"))
            continue
        entries.append(
            _entry(
                first_line + i, raw, title, _none_dash(artist), _none_dash(remix), path
            )
        )
    return _parsed(fmt, tuple(entries), tuple(unreadable), skipped, tuple(notes))


def _parse_text(text: str) -> ParsedPlaylist:
    entries: list[PlaylistEntry] = []
    unreadable: list[UnreadableLine] = []
    skipped = 0
    dashed = False
    for index, line in enumerate(text.splitlines()):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        body = _LIST_NUMBER.sub("", stripped, count=1)
        pair = _split_title_artist(body)
        from_dash = pair is not None
        if pair is None:
            by = _BY_SPLIT.split(body)
            if len(by) >= 2 and by[0].strip() and by[-1].strip():
                title = " by ".join(part.strip() for part in by[:-1])
                pair = (title, by[-1].strip())
        if pair is None:
            if _is_placeholder(stripped, ""):
                skipped += 1
                continue
            unreadable.append(
                _unread(
                    index + 1,
                    stripped,
                    'expected "Title - Artist" or "Title by Artist"',
                )
            )
            continue
        title, artist = pair
        if _is_placeholder(title, artist):
            skipped += 1
            continue
        dashed = dashed or from_dash
        entries.append(_entry(index + 1, stripped, title, artist))
    notes = ('Read each "X - Y" line as title, then artist.',) if dashed else ()
    return _parsed("text", tuple(entries), tuple(unreadable), skipped, notes)


# ── helpers ─────────────────────────────────────────────────────────────────


def _clean(text: str) -> str:
    """Drop a byte-order mark and normalize line endings."""
    return text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")


def _tag(line: str, name: str) -> str:
    return html.unescape(ParseFacade.extract_tag_value(line, name))


def _next_path(lines: list[str], index: int) -> str:
    """The path line after an ``#EXTVDJ`` line: the next non-empty line that
    is not a comment, or empty when another entry comes first."""
    for following in lines[index + 1 :]:
        stripped = following.strip()
        if not stripped:
            continue
        return "" if stripped.startswith("#") else _local_path(stripped)
    return ""


def _local_path(value: str) -> str:
    """The local path a ``file://`` URL names, percent-escapes decoded;
    anything else as written."""
    value = value.strip()
    if not value.lower().startswith("file:"):
        return value
    parts = urlsplit(value)
    path = unquote(parts.path)
    if parts.netloc and parts.netloc.lower() != "localhost":
        return f"//{parts.netloc}{path}"
    if _WINDOWS_DRIVE.match(path):
        return path[1:]
    return path


def _none_dash(value: str) -> str:
    """VirtualDJ writes ``---`` for an empty field."""
    return "" if _ONLY_DASHES.match(value or "") else value.strip()


def _is_placeholder(title: str, artist: str) -> bool:
    """Silence and dash-only entries a DJ uses as spacers, not songs."""
    title = (title or "").strip()
    if not title:
        return bool(artist) and _ONLY_DASHES.match(artist) is not None
    return bool(_SILENCE.match(title)) or bool(_ONLY_DASHES.match(title))


def _split_artist_title(label: str) -> tuple[str, str] | None:
    """``Artist - Title`` split at the first spaced dash: (artist, title)."""
    parts = _DASH_SPLIT.split(label.strip(), maxsplit=1)
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        return parts[0].strip(), parts[1].strip()
    return None


def _split_title_artist(label: str) -> tuple[str, str] | None:
    """``Title - Artist`` split at the last spaced dash: (title, artist). A
    title may have one of its own (``Torn - Radio Edit - Juno Park``)."""
    label = label.strip()
    dashes = list(_DASH_SPLIT.finditer(label))
    if not dashes:
        return None
    return label[: dashes[-1].start()], label[dashes[-1].end() :]


def _from_filename(path: str) -> tuple[str, str] | None:
    """(title, artist) from a song file's name: ``Artist - Title.mp3``, or
    the bare name as the title. A leading track number is dropped."""
    name = (
        PureWindowsPath(path).name
        if "\\" in path and "/" not in path
        else PurePosixPath(path).name
    )
    stem = name
    lowered = name.lower()
    for extension in _AUDIO_EXTENSIONS:
        if lowered.endswith(extension):
            stem = name[: -len(extension)]
            break
    else:
        if "." in name:
            stem = name.rsplit(".", 1)[0]
    stem = _LEADING_NUMBER.sub("", stem, count=1).strip()
    if not stem:
        return None
    pair = _split_artist_title(stem)
    if pair is not None:
        return pair[1], pair[0]
    return stem, ""


def _normal_header(value: str) -> str:
    return " ".join(value.strip().strip('"').lower().replace("_", " ").split())


def _header_columns(row: list[str]) -> dict[str, int] | None:
    """Column index of each known field, or None when the row names no
    title and artist column."""
    names = [_normal_header(cell) for cell in row]
    columns: dict[str, int] = {}
    for key, choices in (
        ("title", TITLE_HEADERS),
        ("artist", ARTIST_HEADERS),
        ("remix", REMIX_HEADERS),
        ("path", PATH_HEADERS),
    ):
        for choice in choices:
            if choice in names:
                columns[key] = names.index(choice)
                break
    if "title" not in columns or "artist" not in columns:
        return None
    return columns


def _split_csv_line(line: str) -> list[str]:
    return next(csv.reader([line], delimiter=_sniff_delimiter(line)), [])


def _sniff_delimiter(sample: str) -> str:
    first = next((line for line in sample.splitlines() if line.strip()), "")
    counts = {d: first.count(d) for d in (",", ";", "\t")}
    best = max(counts, key=lambda d: counts[d])
    return best if counts[best] else ","


def _cell(row: list[str], index: int | None) -> str:
    if index is None or index >= len(row):
        return ""
    return row[index].strip()


def _raw_line(raw_lines: list[str], index: int) -> str:
    return raw_lines[index].strip() if index < len(raw_lines) else ""
