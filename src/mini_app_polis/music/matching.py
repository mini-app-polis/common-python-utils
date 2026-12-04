"""How likely two title/artist pairs are the same song.

:func:`match_level` answers with a :class:`MatchLevel`:

- ``exact``: the same title and artist once case, accents, punctuation,
  spacing, featured artists and common version suffixes are set aside
  (:func:`~mini_app_polis.music.normalization.normalize_for_matching`, then
  folded).
- ``likely``: the same title with an overlapping artist credit (one lists a
  featured artist the other does not, or the names are in another order); or
  the same song with a different version suffix (``(Chromatics Remix)``,
  ``- Radio Edit``) by the same artist.
- ``possible``: close enough to be worth a look: the same title with an
  unrelated artist (often a cover), or titles and artists that differ only by
  a typo.
- ``none``: anything else, or a pair with no title.

The thresholds are in :data:`MATCH_THRESHOLDS`. Pure: standard library only.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from enum import StrEnum

from .normalization import normalize_for_matching


class MatchLevel(StrEnum):
    """How sure a match is, strongest first."""

    EXACT = "exact"
    LIKELY = "likely"
    POSSIBLE = "possible"
    NONE = "none"


@dataclass(frozen=True)
class MatchThresholds:
    """Similarity ratios (0 to 1, :class:`difflib.SequenceMatcher`) for a
    ``possible`` match on a typo."""

    title: float = 0.88
    artist: float = 0.8


#: The thresholds :func:`match_level` uses unless given others.
MATCH_THRESHOLDS = MatchThresholds()

_ARTIST_SPLIT = re.compile(
    r"\s*(?:,|;|/|&|\+|\bx\b|\band\b|\bvs\.?\b|\bwith\b|\bfeat\.?\b|\bft\.?\b|\bfeaturing\b)\s*",
    re.IGNORECASE,
)
_VERSION_SUFFIX = re.compile(r"\s*(?:\([^)]*\)|\[[^\]]*\]|\s[-–—]\s.*)\s*$")
_NOT_WORD = re.compile(r"[^0-9a-z]+")


def fold(value: str) -> str:
    """Lower case, accents removed, ``&`` read as ``and``, every run of
    punctuation and spacing one space."""
    decomposed = unicodedata.normalize("NFKD", value or "")
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    plain = plain.casefold().replace("&", " and ")
    return " ".join(_NOT_WORD.sub(" ", plain).split())


def _title_core(title: str) -> str:
    """The title without trailing version suffixes: ``(…)``, ``[…]`` and
    ``- …``, removed until none is left."""
    core = (title or "").strip()
    while True:
        stripped = _VERSION_SUFFIX.sub("", core).strip()
        if stripped == core or not stripped:
            return fold(core)
        core = stripped


def _artist_names(artist: str) -> frozenset[str]:
    """Each credited name, folded: ``A feat. B & C`` is {a, b, c}."""
    return frozenset(
        name
        for name in (fold(part) for part in _ARTIST_SPLIT.split(artist or ""))
        if name
    )


def _normalized(title: str, artist: str) -> tuple[str, str]:
    norm_title, norm_artist = normalize_for_matching(title or "", artist or "")
    return fold(norm_title), fold(norm_artist)


def match_key(title: str, artist: str) -> str:
    """A key equal for two pairs exactly when :func:`match_level` calls them
    ``exact``: for indexing many entries without comparing every pair."""
    norm_title, norm_artist = _normalized(title, artist)
    return f"{norm_title}\x1f{norm_artist}"


def _ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def match_level(
    a: tuple[str, str],
    b: tuple[str, str],
    *,
    thresholds: MatchThresholds = MATCH_THRESHOLDS,
) -> MatchLevel:
    """How likely ``a`` and ``b``, each ``(title, artist)``, are one song."""
    title_a, artist_a = a
    title_b, artist_b = b
    norm_title_a, norm_artist_a = _normalized(title_a, artist_a)
    norm_title_b, norm_artist_b = _normalized(title_b, artist_b)
    if not norm_title_a or not norm_title_b:
        return MatchLevel.NONE
    if norm_title_a == norm_title_b and norm_artist_a == norm_artist_b:
        return MatchLevel.EXACT

    names_a = _artist_names(artist_a)
    names_b = _artist_names(artist_b)
    shared_artist = bool(names_a & names_b) or (not names_a and not names_b)
    if norm_title_a == norm_title_b and shared_artist:
        return MatchLevel.LIKELY
    core_a = _title_core(title_a)
    core_b = _title_core(title_b)
    if core_a and core_a == core_b and shared_artist:
        return MatchLevel.LIKELY

    if norm_title_a == norm_title_b or (core_a and core_a == core_b):
        return MatchLevel.POSSIBLE
    if _ratio(core_a, core_b) >= thresholds.title and (
        shared_artist or _ratio(norm_artist_a, norm_artist_b) >= thresholds.artist
    ):
        return MatchLevel.POSSIBLE
    return MatchLevel.NONE
