"""``match_level``: how likely two title/artist pairs are the same song."""

from __future__ import annotations

import pytest

from mini_app_polis.music import MatchLevel, MatchThresholds, match_key, match_level
from mini_app_polis.music.matching import fold


@pytest.mark.parametrize(
    ("a", "b"),
    [
        (("Neon Harbor", "Juno Park"), ("Neon Harbor", "Juno Park")),
        (("NEON HARBOR!", "juno  park"), ("neon harbor", "Juno Park")),
        (("Café Song", "Beyoncé"), ("Cafe Song", "Beyonce")),
        (("Neon Harbor (Radio Edit)", "Juno Park"), ("Neon Harbor", "Juno Park")),
        (("Neon Harbor feat. Kit", "Juno Park"), ("Neon Harbor", "Juno Park")),
        (("Rock & Roll", "A & B"), ("Rock and Roll", "A and B")),
        # A featured credit in the artist is set aside too.
        (("Body Back", "Rowan Vale feat. Mia Wren"), ("Body Back", "Rowan Vale")),
    ],
)
def test_exact(a: tuple[str, str], b: tuple[str, str]) -> None:
    assert match_level(a, b) is MatchLevel.EXACT
    assert match_key(*a) == match_key(*b)


@pytest.mark.parametrize(
    ("a", "b"),
    [
        # A second credited artist on one side only.
        (("Body Back", "Rowan Vale & Mia Wren"), ("Body Back", "Rowan Vale")),
        # Same names, other order.
        (("Body Back", "Mia Wren & Rowan Vale"), ("Body Back", "Rowan Vale, Mia Wren")),
        # Version suffix the normalizer does not know, same artist.
        (
            ("Blinding Glow (Chromatics Remix)", "The Wakes"),
            ("Blinding Glow", "The Wakes"),
        ),
        (
            ("Blinding Glow - Extended Version", "The Wakes"),
            ("Blinding Glow [Live]", "The Wakes"),
        ),
        # Neither side has an artist.
        (("Neon Harbor (Live)", ""), ("Neon Harbor", "")),
    ],
)
def test_likely(a: tuple[str, str], b: tuple[str, str]) -> None:
    assert match_level(a, b) is MatchLevel.LIKELY


@pytest.mark.parametrize(
    ("a", "b"),
    [
        # Same title, unrelated artist: often a cover.
        (("Stand By Me", "Ben King"), ("Stand By Me", "Florence Bright")),
        # Same title, one side has no artist.
        (("Stand By Me", "Ben King"), ("Stand By Me", "")),
        # Typo in title and artist.
        (("Neon Harbour", "Juno Parks"), ("Neon Harbor", "Juno Park")),
        # Typo in title, same artist.
        (("Neon Harbr", "Juno Park"), ("Neon Harbor", "Juno Park")),
    ],
)
def test_possible(a: tuple[str, str], b: tuple[str, str]) -> None:
    assert match_level(a, b) is MatchLevel.POSSIBLE


@pytest.mark.parametrize(
    ("a", "b"),
    [
        (("Neon Harbor", "Juno Park"), ("Danger", "Blake Hart")),
        # Close titles, unrelated artists.
        (("Neon Harbour", "Juno Park"), ("Neon Harbor", "Blake Hart")),
        (("", "Juno Park"), ("", "Juno Park")),
        (("Neon Harbor", "Juno Park"), ("!!!", "Juno Park")),
    ],
)
def test_none(a: tuple[str, str], b: tuple[str, str]) -> None:
    assert match_level(a, b) is MatchLevel.NONE


def test_thresholds_can_be_tightened() -> None:
    strict = MatchThresholds(title=0.99, artist=0.99)
    pair = (("Neon Harbour", "Juno Parks"), ("Neon Harbor", "Juno Park"))
    assert match_level(*pair) is MatchLevel.POSSIBLE
    assert match_level(*pair, thresholds=strict) is MatchLevel.NONE


def test_symmetric() -> None:
    a = ("Body Back", "Rowan Vale feat. Mia Wren")
    b = ("Body Back (Acoustic)", "Rowan Vale")
    assert match_level(a, b) is match_level(b, a)


def test_fold() -> None:
    assert fold("  Héllo,   Wörld & Co. ") == "hello world and co"
    assert fold("") == ""


def test_level_values() -> None:
    assert [level.value for level in MatchLevel] == [
        "exact",
        "likely",
        "possible",
        "none",
    ]
