"""mini_app_polis.music

Shared music data utilities used across processors and APIs.
"""

from .matching import (
    MATCH_THRESHOLDS,
    MatchLevel,
    MatchThresholds,
    match_key,
    match_level,
)
from .normalization import normalize_for_matching
from .playlists import (
    PLAYLIST_FORMATS,
    ParsedPlaylist,
    PlaylistEntry,
    PlaylistFormat,
    UnreadableLine,
    detect_format,
    parse_playlist,
)

__all__ = [
    "MATCH_THRESHOLDS",
    "PLAYLIST_FORMATS",
    "MatchLevel",
    "MatchThresholds",
    "ParsedPlaylist",
    "PlaylistEntry",
    "PlaylistFormat",
    "UnreadableLine",
    "detect_format",
    "match_key",
    "match_level",
    "normalize_for_matching",
    "parse_playlist",
]
