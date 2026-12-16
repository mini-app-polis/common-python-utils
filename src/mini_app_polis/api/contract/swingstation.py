"""Contract for the owner's SwingStation stats, as the API keeps them.

music-history-cog reads SwingStation's ``GET /stats`` on a schedule and sends
the numbers here; the API keeps the latest snapshot for reporting and the
wcs site.

    POST /v1/swingstation/stats   store a snapshot (catalog.sets.write)
    GET  /v1/swingstation/stats   the latest snapshot (public)
"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class SwingStationTotals(BaseModel):
    """The DJ's totals. Likes and followers are current totals."""

    sets: int = Field(default=0, ge=0, description="Sets published.")
    views: int = Field(default=0, ge=0, description="Set views.")
    plays: int = Field(default=0, ge=0, description="Song plays.")
    auto_plays: int = Field(default=0, ge=0, description="Plays started by autoplay.")
    listeners: int = Field(default=0, ge=0, description="Distinct listeners.")
    listening_minutes: float = Field(default=0, ge=0, description="Minutes listened.")
    likes: int = Field(default=0, ge=0, description="Set likes.")
    song_likes: int = Field(default=0, ge=0, description="Song likes.")
    followers: int = Field(default=0, ge=0, description="The DJ's followers.")


class SwingStationSetStats(BaseModel):
    """One published set's numbers."""

    id: str = Field(..., description="The set's id on SwingStation.")
    title: str | None = Field(default=None, description="The set's title.")
    date: dt.date | None = Field(default=None, description="The day it was played.")
    url: str | None = Field(default=None, description="The set's page.")
    views: int = Field(default=0, ge=0, description="Views.")
    plays: int = Field(default=0, ge=0, description="Song plays.")
    listeners: int = Field(default=0, ge=0, description="Distinct listeners.")
    likes: int = Field(default=0, ge=0, description="Set likes.")


class SwingStationTopSong(BaseModel):
    """One of the most played songs across the DJ's sets."""

    song_id: str = Field(..., description="The song's id on SwingStation.")
    set_id: str | None = Field(default=None, description="The set it is in.")
    title: str = Field(..., description="Song title.")
    artist: str | None = Field(default=None, description="Song artist.")
    plays: int = Field(default=0, ge=0, description="Plays.")
    likes: int = Field(default=0, ge=0, description="Likes.")


class _Stats(BaseModel):
    """The numbers a snapshot holds: what is sent and what is read back.

    Only the sent form refuses fields it does not know; the one read back
    tolerates them, as every response model does.
    """

    totals: SwingStationTotals = Field(..., description="The DJ's totals.")
    sets: list[SwingStationSetStats] = Field(
        default_factory=list, description="Each published set's numbers."
    )
    top_songs: list[SwingStationTopSong] = Field(
        default_factory=list, description="Most played songs, best first."
    )


class SwingStationStatsIngest(_Stats):
    """A snapshot of the DJ's SwingStation numbers, all time."""

    model_config = ConfigDict(extra="forbid")


class SwingStationStatsSnapshot(_Stats):
    """The latest snapshot the API holds, with when it was taken."""

    captured_at: dt.datetime = Field(..., description="When it was stored.")


class SwingStationStatsStored(BaseModel):
    """What storing a snapshot did."""

    captured_at: dt.datetime = Field(..., description="When it was stored.")
