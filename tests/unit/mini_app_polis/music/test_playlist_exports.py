"""Whole exports from DJ software, read end to end.

The files in ``fixtures/`` are VirtualDJ exports of routine lists, kept byte
for byte in structure (tags, quoting, the ``sep=`` line, silence markers,
duplicate rows, comment columns) with invented names and paths.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from mini_app_polis.music import match_level, parse_playlist

FIXTURES = Path(__file__).parent / "fixtures"

ROUTINES_M3U = [
    (1, "Hooked on an 8 Second Ride", "Chris Ledoux", ""),
    (3, "He's a Pirate", "Klaus Badelt", ""),
    (5, "Beast Mode", "Rokka", ""),
    (9, "Theo Corbin & Beatriz Varga", "ProAm FollowerAm - 2026 - Tempo", ""),
    (11, "Hank Hadley & Wren Bramble", "ProAm FollowerAm - 2026 - Whatcha Want", ""),
    (13, "Otto Lacroix & Leora Ibarra", "ProAm LeaderAm - 2026 - Work Song", ""),
    (
        15,
        "Rafe Salcedo & Lena Tsang",
        "ProAm LeaderAm - 2026 - Soldier - with Ludmila",
        "",
    ),
    (17, "Theo Corbin & Lena Hadley", "ProAm FollowerAm - 2026 - Brighter", ""),
    (
        19,
        "Hank Hadley & Kira Kettle",
        "ProAm FollowerAm - 2026 - Maneater/She Wolf",
        "",
    ),
    (21, "Silas Morrow & Bree Dunmore", "ProAm LeaderAm - 2026 - Recipe for Love", ""),
    (23, "Neil Marsh & Lena Tsang", "ProAm FollowerAm - 2026 - Be a man", ""),
    (27, "Applause", "Lady Gaga", ""),
]

FOLLOWERAM_CSV_FIRST_AND_LAST = [
    (
        3,
        "odile fontaine & bastien delorme",
        "ProAm FollowerAm | ProAm Follower Am Sophisticated - Staying Alive",
        "",
    ),
    (
        24,
        "Sora Park & Felix Andrade",
        "ProAm FollowerAm | Felix & Sora 2026 V1 Mid",
        "",
    ),
]


def _read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_virtualdj_routine_m3u_reads_every_song_and_skips_silence() -> None:
    parsed = parse_playlist(_read("vdj_routines.m3u"), filename="ProAm_Routines.m3u")
    assert parsed.format == "vdj_m3u"
    assert [(e.line, e.title, e.artist, e.remix) for e in parsed.entries] == (
        ROUTINES_M3U
    )
    assert parsed.skipped == 2
    assert parsed.unreadable == ()
    assert all(e.path.startswith("/Users/demo/") for e in parsed.entries)
    assert parsed.entries[-1].path.endswith("Lady GaGa - Applause.mp3")
    assert parsed.entries[0].raw.startswith("#EXTVDJ:<filesize>6770499</filesize>")


def test_virtualdj_routine_csv_reads_every_row() -> None:
    parsed = parse_playlist(
        _read("vdj_followeram.csv"), filename="ProAm_FollowerAm.csv"
    )
    assert parsed.format == "csv"
    assert len(parsed.entries) == 22
    rows = [(e.line, e.title, e.artist, e.remix) for e in parsed.entries]
    assert [rows[0], rows[-1]] == FOLLOWERAM_CSV_FIRST_AND_LAST
    assert [e.line for e in parsed.entries] == list(range(3, 25))
    assert parsed.skipped == 0
    assert parsed.unreadable == ()
    # Bare artist cells and comment columns are kept as they are written.
    assert ("Rosa Calloway & Corinne Linden", "ProAm FollowerAm") in [
        (e.title, e.artist) for e in parsed.entries
    ]
    assert all(e.path == "" for e in parsed.entries)


@pytest.mark.parametrize("filename", [None, "list.txt"])
def test_exports_are_recognised_without_their_file_names(filename: str | None) -> None:
    assert parse_playlist(_read("vdj_routines.m3u"), filename=filename).format == (
        "vdj_m3u"
    )
    assert parse_playlist(_read("vdj_followeram.csv"), filename=filename).format == (
        "csv"
    )


def test_the_two_exports_match_on_the_routines_they_share() -> None:
    m3u = parse_playlist(_read("vdj_routines.m3u"), filename="a.m3u").entries
    csv = parse_playlist(_read("vdj_followeram.csv"), filename="b.csv").entries
    found = sorted(
        (a.title, match_level((a.title, a.artist), (b.title, b.artist)).value)
        for a in m3u
        for b in csv
        if match_level((a.title, a.artist), (b.title, b.artist)).value != "none"
    )
    assert found == [
        ("Neil Marsh & Lena Tsang", "exact"),
        ("Theo Corbin & Beatriz Varga", "exact"),
        ("Theo Corbin & Lena Hadley", "exact"),
    ]


def test_a_duplicate_row_differing_only_in_case_is_an_exact_match() -> None:
    csv = parse_playlist(_read("vdj_followeram.csv"), filename="b.csv").entries
    danger = [e for e in csv if "Danger" in e.artist]
    assert len(danger) == 2
    a, b = danger
    assert match_level((a.title, a.artist), (b.title, b.artist)).value == "exact"


def test_djay_pro_set_csv_reads_every_play_with_its_file_path() -> None:
    parsed = parse_playlist(_read("djay_set.csv"), filename="DJ_Set.csv")
    assert parsed.format == "csv"
    assert parsed.skipped == 0
    assert parsed.unreadable == ()
    assert [e.line for e in parsed.entries] == list(range(2, 18))
    first = parsed.entries[0]
    assert (first.title, first.artist, first.remix) == (
        "Quit Your Job",
        "Maia Wright",
        "",
    )
    # The URL column, read as the local path it names.
    assert (
        first.path == "/Users/demo/Desktop/Demo/__DownloadsWCS/01 - Quit Your Job.mp3"
    )
    titled = {e.title: e for e in parsed.entries}
    assert titled["Working For The Weekend (feat. bbno$)"].artist == "MAX, bbno$"
    assert titled["Boyfriend"].path.endswith(
        "Demo Dumb O'Clock Jams R&B:HipHop/01Boyfriend.mp3"
    )
    # A song played on both decks is two plays, never merged.
    choreo = [e for e in parsed.entries if e.title == "JustMightChoreo"]
    assert [e.line for e in choreo] == [13, 14]
    assert choreo[0].path == choreo[1].path
    assert choreo[0].artist == "Nadia Team"
