"""``parse_playlist``: song lists from DJ software, read into title and artist.

The fixtures mimic real exports' structure with invented names and paths.
"""

from __future__ import annotations

import time

import pytest

from mini_app_polis.music import PLAYLIST_FORMATS, detect_format, parse_playlist

VDJ_M3U = """\
#EXTVDJ:<filesize>6770499</filesize><artist>Rowan Vale</artist><title>Eight Second Ride</title><songlength>196.368</songlength>
/Users/dj/Music/FX-Bumper/_MCIntro/10 Eight Second Ride.m4a
#EXTVDJ:<filesize>964176</filesize><artist>---</artist><title>---SILENCE---</title><remix>---</remix><songlength>30.093</songlength>
/Users/dj/Music/Silence 30s.mp3
#EXTVDJ:<filesize>1444971</filesize><artist>Kit Marlowe &amp; The Tides</artist><title>He&apos;s a Sailor</title><remix>Extended Mix</remix><songlength>90.175</songlength>
/Users/dj/Music/Kit Marlowe/15 He's a Sailor.mp3
#EXTVDJ:<filesize>1200837</filesize><artist>Pro Division - 2026 - Tempo</artist><title>Alex Doe & Sam Roe</title><songlength>143.868</songlength>
/Users/dj/Routines/2026/AlexDoe_SamRoe_2026_Tempo_v01.m4a
#EXTVDJ:<filesize>1200837</filesize><artist>Pro Division - 2026 - Tempo</artist><title>Alex Doe & Sam Roe</title><songlength>143.868</songlength>
/Users/dj/Routines/2026/AlexDoe_SamRoe_2026_Tempo_v01.m4a
"""

VDJ_CSV = """\
sep=,
"Label","Title","Remix","Artist","Comment","Genre","Bpm","Length","Year","Last Play"
"","Neon Harbor","","Juno Park","","Pop","93.1","02:05","2027",""
"","What's Up Danger","Radio Edit","Blake Hart","","Pop","103.0","02:33","2027",""
"","what's up danger","","Blake Hart","","Pop","98.8","02:33","2027",""
"","","","Nobody","","","","","",""
"","---SILENCE---","---","---","","","","00:30","",""
"""


def test_vdj_m3u_reads_tags_paths_and_skips_silence() -> None:
    parsed = parse_playlist(VDJ_M3U)
    assert parsed.format == "vdj_m3u"
    assert parsed.skipped == 1
    assert parsed.unreadable == ()
    first, second, routine, repeat = parsed.entries
    assert (first.title, first.artist, first.remix) == (
        "Eight Second Ride",
        "Rowan Vale",
        "",
    )
    assert first.path.endswith("10 Eight Second Ride.m4a")
    assert first.line == 1
    assert first.raw.startswith("#EXTVDJ:")
    # XML entities decoded, remix kept.
    assert (second.title, second.artist, second.remix) == (
        "He's a Sailor",
        "Kit Marlowe & The Tides",
        "Extended Mix",
    )
    # Routine music's repurposed tags are kept as they are.
    assert (routine.title, routine.artist) == (
        "Alex Doe & Sam Roe",
        "Pro Division - 2026 - Tempo",
    )
    # Never deduplicated.
    assert (repeat.title, repeat.artist) == (routine.title, routine.artist)


def test_vdj_m3u_without_play_times_is_read() -> None:
    # The history parser skips entries with no <time>/<lastplaytime>; these have none.
    assert len(parse_playlist(VDJ_M3U).entries) == 4


def test_vdj_m3u_missing_title_falls_back_to_file_name_or_is_unreadable() -> None:
    text = (
        "#EXTVDJ:<artist>Juno Park</artist>\n/Music/03 Juno Park - Neon Harbor.mp3\n"
        "#EXTVDJ:<artist>Nobody</artist>\n#EXTVDJ:<artist>x</artist><title>Real</title>\n"
    )
    parsed = parse_playlist(text)
    assert [(e.title, e.artist) for e in parsed.entries] == [
        ("Neon Harbor", "Juno Park"),
        ("Real", "x"),
    ]
    assert parsed.entries[1].path == ""
    assert [u.reason for u in parsed.unreadable] == ["no title tag"]


def test_vdj_m3u_title_from_bare_file_name() -> None:
    parsed = parse_playlist(
        "#EXTVDJ:<filesize>1</filesize>\nC:\\Music\\Neon Harbor.wav\n"
    )
    assert [(e.title, e.artist) for e in parsed.entries] == [("Neon Harbor", "")]


def test_vdj_csv_skips_sep_line_and_reads_named_columns() -> None:
    parsed = parse_playlist(VDJ_CSV, filename="ProAm.csv")
    assert parsed.format == "csv"
    assert [(e.title, e.artist, e.remix) for e in parsed.entries] == [
        ("Neon Harbor", "Juno Park", ""),
        ("What's Up Danger", "Blake Hart", "Radio Edit"),
        ("what's up danger", "Blake Hart", ""),
    ]
    assert parsed.entries[0].line == 3
    assert parsed.entries[0].raw.startswith('"","Neon Harbor"')
    assert parsed.skipped == 1
    assert [(u.line, u.reason) for u in parsed.unreadable] == [(6, "no title")]


def test_csv_without_title_and_artist_columns_is_unreadable() -> None:
    parsed = parse_playlist("Name,Bpm\nfoo,120\n", format="csv")
    assert parsed.entries == ()
    assert len(parsed.unreadable) == 2
    assert "header" in parsed.unreadable[0].reason


def test_csv_semicolon_delimited_with_location_column() -> None:
    text = "Track Title;Artist;Location\nNeon Harbor;Juno Park;/m/neon.mp3\n"
    parsed = parse_playlist(text)
    assert parsed.format == "csv"
    (entry,) = parsed.entries
    assert (entry.title, entry.artist, entry.path) == (
        "Neon Harbor",
        "Juno Park",
        "/m/neon.mp3",
    )


def test_empty_csv() -> None:
    assert parse_playlist("", format="csv").entries == ()
    assert parse_playlist("sep=,\n", format="csv").entries == ()


def test_tsv_paste_with_header() -> None:
    text = "Artist\tTitle\tBPM\nJuno Park\tNeon Harbor\t120\n\nBlake Hart\tDanger\t98\n"
    parsed = parse_playlist(text)
    assert parsed.format == "tsv"
    assert [(e.title, e.artist) for e in parsed.entries] == [
        ("Neon Harbor", "Juno Park"),
        ("Danger", "Blake Hart"),
    ]
    assert parsed.notes == ()


def test_tsv_paste_without_header_reads_title_then_artist_and_says_so() -> None:
    parsed = parse_playlist("Neon Harbor\tJuno Park\nDanger\tBlake Hart\n")
    assert parsed.format == "tsv"
    assert [(e.title, e.artist) for e in parsed.entries] == [
        ("Neon Harbor", "Juno Park"),
        ("Danger", "Blake Hart"),
    ]
    assert parsed.notes and "first column as title" in parsed.notes[0]


def test_empty_tsv() -> None:
    assert parse_playlist("\n\n", format="tsv").entries == ()


def test_tsv_file_name() -> None:
    assert detect_format("Neon Harbor", filename="list.tsv") == "tsv"


def test_generic_m3u_with_extinf_and_bare_paths() -> None:
    text = (
        "#EXTM3U\n"
        "#EXTINF:215,Juno Park - Neon Harbor\n/m/a.mp3\n"
        "#EXTINF:100,Just A Title\n/m/b.mp3\n"
        "#EXTINF:30,---SILENCE---\n/m/s.mp3\n"
        "#EXTINF:30,--- - ---SILENCE---\n/m/s2.mp3\n"
        "/m/07 Blake Hart - Danger.flac\n"
        "/m/Silence.mp3\n"
        "/m/.mp3\n"
        "#EXTINF:99,Kit Marlowe - Last One\n"
    )
    parsed = parse_playlist(text)
    assert parsed.format == "m3u"
    assert [(e.title, e.artist, e.path) for e in parsed.entries] == [
        ("Neon Harbor", "Juno Park", "/m/a.mp3"),
        ("Just A Title", "", "/m/b.mp3"),
        ("Danger", "Blake Hart", "/m/07 Blake Hart - Danger.flac"),
        ("Last One", "Kit Marlowe", ""),
    ]
    assert parsed.skipped == 3
    assert [u.reason for u in parsed.unreadable] == ["no song name in path"]


def test_m3u_trailing_extinf_without_a_song() -> None:
    parsed = parse_playlist("#EXTINF:12\n", format="m3u")
    assert parsed.entries == ()
    assert parsed.unreadable[0].reason == "no song after #EXTINF"


def test_m3u_by_file_name_only() -> None:
    assert detect_format("/m/a.mp3\n", filename="set.m3u8") == "m3u"


def test_plain_text_lines() -> None:
    text = (
        "# my plan\n"
        "1. Neon Harbor - Juno Park\n"
        "Danger by Blake Hart\n"
        "Stand By Me – Kit Marlowe\n"
        "Torn - Radio Edit - Juno Park\n"
        "just some words\n"
        "---SILENCE---\n"
        "\n"
    )
    parsed = parse_playlist(text)
    assert parsed.format == "text"
    assert [(e.title, e.artist) for e in parsed.entries] == [
        ("Neon Harbor", "Juno Park"),
        ("Danger", "Blake Hart"),
        ("Stand By Me", "Kit Marlowe"),
        ("Torn - Radio Edit", "Juno Park"),
    ]
    assert parsed.skipped == 1
    assert parsed.unreadable[0].line == 6
    assert parsed.notes == ('Read each "X - Y" line as title, then artist.',)


def test_text_labelled_by_the_word_by_needs_no_note() -> None:
    parsed = parse_playlist("Danger by Blake Hart\n")
    assert [(e.title, e.artist) for e in parsed.entries] == [("Danger", "Blake Hart")]
    assert parsed.notes == ()


def test_text_with_dash_placeholder() -> None:
    parsed = parse_playlist("--- - ---\n", format="text")
    assert parsed.skipped == 1


def test_byte_order_mark_and_windows_line_endings() -> None:
    parsed = parse_playlist("﻿Neon Harbor - Juno Park\r\nDanger - Blake Hart\r\n")
    assert [e.title for e in parsed.entries] == ["Neon Harbor", "Danger"]


def test_unknown_format_is_refused() -> None:
    with pytest.raises(ValueError):
        parse_playlist("x", format="xml")  # type: ignore[arg-type]


def test_formats_listed() -> None:
    assert set(PLAYLIST_FORMATS) == {"vdj_m3u", "m3u", "csv", "tsv", "text"}


def test_csv_detected_from_header_without_file_name() -> None:
    assert detect_format("Title,Artist\nA,B\n") == "csv"


def test_csv_file_name_without_header_is_csv() -> None:
    assert detect_format("hello", filename="x.CSV") == "csv"


def test_a_few_hundred_songs_parse_quickly() -> None:
    line = (
        "#EXTVDJ:<artist>Juno Park</artist><title>Neon Harbor {}</title>\n/m/{}.mp3\n"
    )
    text = "".join(line.format(i, i) for i in range(500))
    start = time.perf_counter()
    parsed = parse_playlist(text)
    assert len(parsed.entries) == 500
    assert time.perf_counter() - start < 1.0


@pytest.mark.parametrize(
    ("cell", "path"),
    [
        (
            "file:///Users/dj/Music/My%20Song%20(Edit).mp3",
            "/Users/dj/Music/My Song (Edit).mp3",
        ),
        ("file://localhost/Users/dj/a%26b.mp3", "/Users/dj/a&b.mp3"),
        ("file:///C:/Music/Song%20One.mp3", "C:/Music/Song One.mp3"),
        ("file://nas/share/Song.mp3", "//nas/share/Song.mp3"),
        ("C:\\Music\\Song.mp3", "C:\\Music\\Song.mp3"),
        ("https://example.com/Song%20One.mp3", "https://example.com/Song%20One.mp3"),
    ],
)
def test_a_url_column_is_read_as_the_local_path(cell: str, path: str) -> None:
    text = f'"Title","Artist","URL"\n"Song","Band","{cell}"\n'
    (entry,) = parse_playlist(text, filename="set.csv").entries
    assert entry.path == path


def test_m3u_file_urls_are_read_as_local_paths() -> None:
    text = "#EXTM3U\nfile:///Users/dj/Music/Band%20-%20Song%20One.mp3\n"
    (entry,) = parse_playlist(text, filename="set.m3u").entries
    assert (entry.title, entry.artist) == ("Song One", "Band")
    assert entry.path == "/Users/dj/Music/Band - Song One.mp3"
