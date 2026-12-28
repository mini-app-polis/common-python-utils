"""Venue and event names resolved through the alias list."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from mini_app_polis.music.venues import VenueAliases, venue_key

ALIASES = VenueAliases(
    [
        ("GNDC", "Grand National Dance Championship"),
        ("DCSX", "DC Swing eXperience"),
        ("The Open", "The Open World Swing Dance Championships"),
        ("Triune Masonic Temple", "The Historic Triune Masonic Temple"),
    ]
)


@pytest.mark.parametrize(
    ("a", "b"),
    [("TC Rebels", "TCRebels"), ("Swingin' Into Spring", "swingin into spring")],
)
def test_case_spaces_and_punctuation_do_not_matter(a, b) -> None:
    assert venue_key(a) == venue_key(b)


@pytest.mark.parametrize(
    ("name", "resolved"),
    [
        ("GNDC", "Grand National Dance Championship"),
        (" gndc ", "Grand National Dance Championship"),
        ("D.C.S.X.", "DC Swing eXperience"),
        ("DCSX Saturday", "DC Swing eXperience Saturday"),
        (
            "The Open Friday Night",
            "The Open World Swing Dance Championships Friday Night",
        ),
        ("Triune Masonic Temple", "The Historic Triune Masonic Temple"),
        ("Grand National Dance Championship", "Grand National Dance Championship"),
        ("Swing Fling", "Swing Fling"),
        ("", ""),
    ],
)
def test_a_name_resolves_to_the_name_it_stands_for(name, resolved) -> None:
    assert ALIASES.resolve(name) == resolved


@pytest.mark.parametrize(
    "name",
    [
        "The Open World Swing Dance Championships",
        "The Open World Swing Dance Championships Saturday",
        "DC Swing eXperience Saturday",
    ],
)
def test_a_full_name_an_alias_begins_is_not_expanded_again(name) -> None:
    assert ALIASES.resolve(name) == name
    assert ALIASES.same("The Open", "the open world swing dance championships")


def test_the_longest_leading_alias_wins() -> None:
    aliases = VenueAliases([("The", "Nope"), ("The Open", "The Open World")])
    assert aliases.resolve("The Open Saturday") == "The Open World Saturday"


def test_two_names_are_the_same_venue_once_resolved() -> None:
    assert ALIASES.same("GNDC", "grand national dance championship")
    assert ALIASES.same("TCRebels", "TC Rebels")
    assert not ALIASES.same("GNDC", "DCSX")
    assert not ALIASES.same("", "")


def test_built_from_the_apis_items_and_empty_is_harmless() -> None:
    items = [SimpleNamespace(alias="NEDF", venue="New England Dance Festival")]
    assert (
        VenueAliases.from_items(items).resolve("NEDF") == "New England Dance Festival"
    )
    assert len(VenueAliases()) == 0
    assert VenueAliases().resolve(" GNDC ") == "GNDC"
    assert len(VenueAliases([("", "x"), ("y", " ")])) == 0
