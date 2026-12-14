"""The catalog lookup key: one track, built the same way for a play and a file."""

from __future__ import annotations

import pytest

from mini_app_polis.music import build_ingest_tracks, catalog_key, ingest_track


def test_converts_mmss_length_and_skips_empty_title_or_artist():
    tracks = build_ingest_tracks(
        [
            {"play_order": 1, "title": "Song", "artist": "Artist", "length": "02:30"},
            {"play_order": 2, "title": "", "artist": "Artist", "length": "01:00"},
            {"play_order": 3, "title": "Song2", "artist": "", "length": "01:00"},
        ]
    )

    assert len(tracks) == 1
    assert tracks[0].length_secs == 150


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("4:02", 242),
        ("120:00", 7200),
        ("4:60", None),
        ("4m02", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_length_secs(value, expected):
    assert catalog_key._parse_length_secs(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("21:04", "21:04"),
        ("9:04:30", "9:04:30"),
        (" ", None),
        ("late", None),
        (None, None),
    ],
)
def test_parse_play_time(value, expected):
    assert catalog_key._parse_play_time(value) == expected


def test_drops_unparseable_numbers_and_keeps_the_row():
    [track] = build_ingest_tracks(
        [
            {
                "play_order": "n/a",
                "title": "Song",
                "artist": "Artist",
                "bpm": "fast",
                "year": "'90s",
                "play_time": "21:04",
                "remix": "  ",
            }
        ]
    )

    assert track.bpm is None
    assert track.release_year is None
    assert track.play_order == 1
    assert track.remix is None
    assert str(track.play_time) == "21:04:00"


def test_a_row_without_play_order_is_numbered_among_the_tracks_kept():
    tracks = build_ingest_tracks(
        [
            {"title": "One", "artist": "A"},
            {"title": "", "artist": "B"},
            {"title": "Two", "artist": "C"},
        ]
    )

    assert [t.play_order for t in tracks] == [1, 2]


def test_text_is_stripped_and_an_empty_field_is_none():
    [track] = build_ingest_tracks(
        [
            {
                "title": "  Temple ",
                "artist": " Thomas Gold",
                "label": " ",
                "comment": "",
                "genre": " House ",
            }
        ]
    )

    assert track.title == "Temple"
    assert track.artist == "Thomas Gold"
    assert track.genre == "House"
    assert track.label is None
    assert track.comment is None


def test_ingest_track_is_built_the_way_a_set_import_builds_it():
    track = ingest_track(
        {"title": "Temple", "artist": "Thomas Gold", "bpm": "124", "year": "2019"}
    )

    assert track is not None
    assert (track.title, track.artist, track.bpm, track.release_year) == (
        "Temple",
        "Thomas Gold",
        124.0,
        2019,
    )


@pytest.mark.parametrize(
    "row",
    [{}, {"title": "Temple", "artist": ""}, {"title": " ", "artist": "Thomas Gold"}],
)
def test_a_row_with_no_title_or_artist_has_no_track(row):
    assert ingest_track(row) is None


def test_a_file_and_a_play_of_it_have_the_same_key():
    """The key a library file is looked up by is byte-for-byte the track a
    set import sends for the same fields."""
    row = {
        "title": "Temple",
        "artist": "Thomas Gold",
        "remix": "Club Mix",
        "label": "Spinnin'",
        "genre": "House",
        "length": "3:45",
        "bpm": "124",
        "year": "2019",
    }

    from_file = ingest_track(row)
    [from_play] = build_ingest_tracks([row])

    assert from_file is not None
    assert from_file.model_dump_json() == from_play.model_dump_json()
