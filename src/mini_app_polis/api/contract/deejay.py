"""Contract for the catalog calls deejay-cog makes.

``POST /v1/ingest``, ``POST /v1/live-plays`` and ``POST /v1/spotify/playlists``,
``GET /v1/sets`` to see which sets the API already holds, and
``POST /v1/catalog/lookup`` to find the catalog entries tracks belong to.
"""

from __future__ import annotations

import datetime as dt
import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class IngestTrack(BaseModel):
    """TODO: describe this class."""

    play_order: int | None = Field(
        default=None, description="Semantic value for play order."
    )
    play_time: dt.time | None = Field(
        default=None, description="Semantic value for play time."
    )

    label: str | None = Field(default=None, description="Semantic value for label.")
    title: str = Field(..., description="Title value for this record.")
    remix: str | None = Field(default=None, description="Semantic value for remix.")
    artist: str = Field(..., description="Artist name associated with this record.")
    comment: str | None = Field(default=None, description="Semantic value for comment.")

    genre: str | None = Field(default=None, description="Semantic value for genre.")
    bpm: float | None = Field(default=None, description="Semantic value for bpm.")
    release_year: int | None = Field(
        default=None, description="Semantic value for release year."
    )
    length_secs: int | None = Field(
        default=None, description="Semantic value for length secs."
    )

    model_config = ConfigDict(extra="forbid")


class IngestSet(BaseModel):
    """Payload for ingesting one DJ set and its tracks."""

    set_date: dt.date = Field(..., description="Calendar date the set was played.")
    venue: str = Field(..., description="Venue name for the set or play.")
    source_file: str = Field(..., description="Semantic value for source file.")
    tracks: list[IngestTrack] = Field(..., description="Semantic value for tracks.")


class IngestResponseData(BaseModel):
    """Result counters produced by set-ingest operations."""

    set_id: uuid.UUID = Field(..., description="Semantic value for set id.")
    tracks_created: int = Field(..., description="Semantic value for tracks created.")
    catalog_new: int = Field(..., description="Semantic value for catalog new.")
    catalog_updated: int = Field(..., description="Semantic value for catalog updated.")
    catalog_unchanged: int = Field(
        ..., description="Semantic value for catalog unchanged."
    )


class LivePlayIngest(BaseModel):
    """One live-play row accepted by ingest endpoints."""

    played_at: dt.datetime = Field(..., description="Semantic value for played at.")
    title: str = Field(..., description="Title value for this record.")
    artist: str = Field(..., description="Artist name associated with this record.")

    model_config = ConfigDict(extra="forbid")


class LivePlaysIngest(BaseModel):
    """Batch payload for live-play ingest."""

    plays: list[LivePlayIngest] = Field(..., description="Semantic value for plays.")

    model_config = ConfigDict(extra="forbid")


class LivePlaysResponseData(BaseModel):
    """Ingest counters for live-play upsert operations."""

    inserted: int = Field(..., description="Semantic value for inserted.")
    skipped: int = Field(..., description="Semantic value for skipped.")


class SpotifyPlaylistIngest(BaseModel):
    """One Spotify playlist payload accepted for ingest."""

    id: str = Field(
        ..., description="Unique identifier for this spotifyplaylistingest."
    )
    name: str = Field(..., description="Human-readable name.")
    url: str = Field(..., description="Semantic value for url.")
    uri: str = Field(..., description="Semantic value for uri.")
    type: str = Field(default="playlist", description="Semantic value for type.")
    public: bool = Field(default=True, description="Semantic value for public.")
    collaborative: bool = Field(
        default=False, description="Semantic value for collaborative."
    )
    snapshot_id: str | None = Field(
        default=None, description="Semantic value for snapshot id."
    )
    tracks_total: int = Field(default=0, description="Semantic value for tracks total.")
    owner_id: str = Field(
        ..., description="Owner identity associated with this record."
    )
    owner_name: str | None = Field(
        default=None, description="Semantic value for owner name."
    )

    model_config = ConfigDict(extra="forbid")


class SpotifyPlaylistsIngest(BaseModel):
    """Batch payload for Spotify playlist ingest."""

    playlists: list[SpotifyPlaylistIngest] = Field(
        ..., description="Semantic value for playlists."
    )

    model_config = ConfigDict(extra="forbid")


class SpotifyPlaylistsIngestResponse(BaseModel):
    """Ingest counters for Spotify playlist upserts."""

    upserted: int = Field(..., description="Semantic value for upserted.")
    unchanged: int = Field(..., description="Semantic value for unchanged.")


class TidalPlaylistIngest(BaseModel):
    """One TIDAL playlist the owner's account holds, as the cog read it.

    TIDAL has no snapshot id: ``last_modified_at`` (the playlist's
    ``lastModifiedAt``) is what tells the API whether it changed.
    """

    id: str = Field(..., description="TIDAL playlist id.")
    name: str = Field(..., description="Human-readable name.")
    url: str = Field(..., description="The playlist's page on tidal.com.")
    public: bool = Field(
        default=True, description="Whether TIDAL's accessType is PUBLIC."
    )
    tracks_total: int = Field(
        default=0, ge=0, description="Items in the playlist (numberOfItems)."
    )
    last_modified_at: dt.datetime | None = Field(
        default=None, description="TIDAL's lastModifiedAt, for change detection."
    )
    owner_id: str = Field(..., description="TIDAL user id of the playlist's owner.")

    model_config = ConfigDict(extra="forbid")


class TidalPlaylistsIngest(BaseModel):
    """Batch payload for TIDAL playlist ingest."""

    playlists: list[TidalPlaylistIngest] = Field(
        ..., description="The playlists to store."
    )

    model_config = ConfigDict(extra="forbid")


class TidalPlaylistsIngestResponse(BaseModel):
    """Ingest counters for TIDAL playlist upserts."""

    upserted: int = Field(..., description="Playlists inserted or changed.")
    unchanged: int = Field(..., description="Playlists already stored as sent.")


class SetListItem(BaseModel):
    """One set as ``GET /v1/sets`` lists it.

    ``source_file`` is what the cog sent as the set's source file: the
    sheet's base name. It is how a caller tells which of its sheets the API
    already has.
    """

    id: uuid.UUID = Field(..., description="The set's id.")
    set_date: dt.date = Field(..., description="Calendar date the set was played.")
    year: int = Field(..., description="Year of set_date.")
    venue: str = Field(..., description="Venue name for the set.")
    source_file: str | None = Field(
        default=None, description="Source file the set was ingested from."
    )
    track_count: int = Field(default=0, description="Number of tracks in the set.")
    spotify_playlist_id: str | None = Field(
        default=None, description="The set's Spotify playlist id, once published."
    )
    spotify_playlist_url: str | None = Field(
        default=None, description="The set's Spotify playlist URL, once published."
    )
    start_time: dt.time | None = Field(
        default=None,
        description="When the set started, as music-history-cog resolved it.",
    )
    swingstation_set_id: str | None = Field(
        default=None, description="The set's id on SwingStation, once published."
    )
    swingstation_url: str | None = Field(
        default=None, description="The set's page on SwingStation, once published."
    )
    location: str | None = Field(
        default=None,
        description="Where the set was played, as its calendar event gives it.",
    )
    city: str | None = Field(default=None, description="The venue's city.")
    region: str | None = Field(
        default=None, description="The venue's state or region, when it has one."
    )
    country: str | None = Field(
        default=None, description="The venue's country (ISO 3166-1 alpha-2)."
    )
    time_zone: str | None = Field(
        default=None, description="The venue's IANA time zone."
    )
    event_type: str | None = Field(
        default=None,
        description="What the set was played at: 'convention' or 'local event'.",
    )


class SetPublishing(BaseModel):
    """Where a set has been published, and where and when it was played, as
    music-history-cog records it.

    Every field is optional, and only the fields sent are changed: a call
    that records the SwingStation link leaves the playlist alone.
    """

    spotify_playlist_id: str | None = Field(
        default=None, description="The set's Spotify playlist id."
    )
    spotify_playlist_url: str | None = Field(
        default=None, description="The set's Spotify playlist URL."
    )
    start_time: dt.time | None = Field(
        default=None, description="When the set started (local time)."
    )
    swingstation_set_id: str | None = Field(
        default=None, description="The set's id on SwingStation."
    )
    swingstation_url: str | None = Field(
        default=None, description="The set's page on SwingStation."
    )
    location: str | None = Field(
        default=None,
        description="Where the set was played, as its calendar event gives it.",
    )
    city: str | None = Field(default=None, description="The venue's city.")
    region: str | None = Field(
        default=None, description="The venue's state or region, when it has one."
    )
    country: str | None = Field(
        default=None, description="The venue's country (ISO 3166-1 alpha-2)."
    )
    time_zone: str | None = Field(
        default=None, description="The venue's IANA time zone."
    )
    event_type: str | None = Field(
        default=None,
        description="What the set was played at: 'convention' or 'local event'.",
    )

    model_config = ConfigDict(extra="forbid")


#: The most tracks one catalog lookup takes.
CATALOG_LOOKUP_MAX_TRACKS = 200


class CatalogLookupRequest(BaseModel):
    """Tracks to find in the caller's catalog, as a set import sends them.

    Each track is resolved the way a play of it is when its set is
    ingested, so a file and its plays name the same catalog entry. Nothing
    is recorded: no play, no new entry.
    """

    tracks: list[IngestTrack] = Field(
        ...,
        min_length=1,
        max_length=CATALOG_LOOKUP_MAX_TRACKS,
        description="The tracks to look up, in the order the answers come back.",
    )

    model_config = ConfigDict(extra="forbid")


#: The library a catalog entry belongs to: ``main``, or ``fx`` for FX Music
#: (the fx and bumper music for events). A library file links only to an
#: entry of its own library.
CatalogLibrary = Literal["main", "fx"]


class CatalogMatch(BaseModel):
    """The catalog entry a track belongs to, with the fields a tag carries."""

    id: uuid.UUID = Field(..., description="The catalog entry's id.")
    title: str = Field(..., description="The song's title, as the catalog names it.")
    remix: str | None = Field(
        default=None, description="The version (remix, live, acoustic), if any."
    )
    artist: str = Field(..., description="The artist, as the catalog spells it.")
    label: str | None = Field(default=None, description="The record label.")
    genre: str | None = Field(default=None, description="The genre.")
    bpm: float | None = Field(default=None, description="Beats per minute.")
    release_year: int | None = Field(default=None, description="The release year.")
    owner_edit: bool = Field(
        default=False,
        description="Whether the entry's version is an owner edit, not a published one.",
    )
    cut_from_id: uuid.UUID | None = Field(
        default=None,
        description="For an owner edit, the published entry it was cut from, if known.",
    )
    library: CatalogLibrary = Field(
        default="main",
        description="The library the entry belongs to: main, or fx for FX Music.",
    )


class VenueAlias(BaseModel):
    """One alias of a venue or event name, and the name it stands for
    (``GET /v1/venues/aliases``). Resolve names with
    :class:`mini_app_polis.music.VenueAliases`."""

    alias: str = Field(..., description="A way the name is written, e.g. GNDC.")
    venue: str = Field(
        ...,
        description="The name it stands for, e.g. Grand National Dance Championship.",
    )
