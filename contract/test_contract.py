"""Live contract suite: the fleet's endpoint catalog, checked against the
deployed development API.

The unit tests in tests/ prove the client sends and parses what the catalog
describes. This suite proves the API still answers that way. Every catalog
endpoint is called through the same typed method a cog uses, so a response
the API renames, drops, retypes or makes nullable fails validation here
before a cog meets it. It also pins what a schema cannot see: which
endpoints refuse an unauthenticated caller, in the error envelope, and the
deduplication the cogs' retries rely on.

Writes are real and fixed: each payload uses the same identifiers every run,
and each endpoint upserts or deduplicates on them. See harness.py for that,
and for the guards that keep the suite off production.

Run: uv run pytest contract --no-cov
Needs CONTRACT_API_URL and CONTRACT_SUITE_API_KEY. Tests run in file order,
and the ledger check is last, so run the whole module rather than a subset.
"""

from __future__ import annotations

import datetime as dt
import uuid
from collections.abc import Iterator

import httpx
import pytest

from mini_app_polis.api import KaianoApiError
from mini_app_polis.api.contract import (
    ENDPOINTS,
    CatalogLookupRequest,
    Envelope,
    ErrorEnvelope,
    IngestSet,
    IngestTrack,
    LivePlayIngest,
    LivePlaysIngest,
    NotifyRequest,
    PipelineEvaluationCreate,
    PipelineEvaluationItem,
    SetPublishing,
    SpotifyPlaylistIngest,
    SpotifyPlaylistsIngest,
    SwingStationStatsIngest,
    SwingStationTopSong,
    SwingStationTotals,
    TidalPlaylistIngest,
    TidalPlaylistsIngest,
    WcsTranscriptCreate,
    WcsWikiFacetDecision,
    WcsWikiFacetsState,
    WcsWikiLinkedStatement,
    WcsWikiLinksState,
    WcsWikiPage,
    WcsWikiPagesWrite,
    WcsWikiProseEntry,
    WcsWikiProseRevision,
    WcsWikiProseState,
    WcsWikiReference,
    WcsWikiThinEntity,
    WcsWikiThinQuote,
    WcsWikiThinWrite,
)

from .harness import (
    MACHINE_NAME,
    NOT_EXERCISED,
    ContractConfig,
    ContractConfigError,
    Ledger,
    LedgerClient,
    load_config,
    not_deployed,
    preflight,
    wait_until_ready,
)

#: Every fixture is named with this, so anything the suite wrote is findable.
FIXTURE = "contract-suite-fixture"

#: Far enough back that nothing the suite writes surfaces in a "recent" view.
FIXTURE_DATE = dt.date(2000, 1, 1)


@pytest.fixture(scope="module")
def config() -> ContractConfig:
    """The run's configuration, once the API is awake and answering.

    Every other fixture and test depends on this one, so nothing calls a
    development API that is still waking from its sleep.
    """
    try:
        config = load_config()
        wait_until_ready(config)
    except ContractConfigError as exc:
        pytest.exit(str(exc), returncode=2)
    return config


@pytest.fixture(scope="module")
def unserved(config: ContractConfig) -> dict[str, str]:
    """The catalog endpoints the development API does not serve yet."""
    try:
        return not_deployed(config)
    except ContractConfigError as exc:
        pytest.exit(str(exc), returncode=2)


@pytest.fixture(scope="module")
def ledger(unserved: dict[str, str]) -> Ledger:
    ledger = Ledger()
    for name, reason in {**NOT_EXERCISED, **unserved}.items():
        ledger.skip(name, reason)
    return ledger


@pytest.fixture(scope="module")
def api(config: ContractConfig, ledger: Ledger) -> Iterator[LedgerClient]:
    client = LedgerClient(config, ledger)
    try:
        preflight(client)
    except ContractConfigError as exc:
        pytest.exit(str(exc), returncode=2)
    yield client


# ── Access rules ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "endpoint",
    [e for e in ENDPOINTS if e.scope is not None],
    ids=lambda e: e.name,
)
def test_refuses_an_unauthenticated_caller_in_the_error_envelope(
    config: ContractConfig, api: LedgerClient, unserved: dict[str, str], endpoint
) -> None:
    """A scoped endpoint answers 401, in the envelope, before reading the body.

    The empty body is deliberate: authentication runs before validation, so
    nothing here reaches a handler, and the run endpoints are safe to probe
    even though development has no queues.
    """
    if endpoint.name in unserved:
        pytest.skip(unserved[endpoint.name])
    response = httpx.request(
        endpoint.method,
        f"{config.api_url}{endpoint.path}",
        json={} if endpoint.method == "POST" else None,
        timeout=30.0,
    )

    assert response.status_code == 401, response.text
    ErrorEnvelope.model_validate(response.json())


def test_lists_evaluations_without_authentication(
    config: ContractConfig, api: LedgerClient
) -> None:
    """GET /v1/evaluations is public; evaluator-cog relies on nothing more."""
    response = httpx.get(
        f"{config.api_url}/v1/evaluations", params={"limit": 1}, timeout=30.0
    )

    assert response.status_code == 200, response.text
    Envelope[list[PipelineEvaluationItem]].model_validate(response.json())


def test_lists_feature_flags(api: LedgerClient) -> None:
    """deejay-cog reads each step's mode from its flag at the start of a run."""
    flags = api.list_flags()

    assert flags
    assert all(flag.name for flag in flags)


# ── deejay-cog ────────────────────────────────────────────────────────────


def test_ingest_is_idempotent_on_source_file(api: LedgerClient) -> None:
    payload = IngestSet(
        set_date=FIXTURE_DATE,
        venue="Contract Suite",
        source_file=f"{FIXTURE}.csv",
        tracks=[IngestTrack(play_order=1, title=FIXTURE, artist="Contract Suite")],
    )

    api.ingest(payload)
    again = api.ingest(payload)

    assert again.tracks_created == 0


def test_lists_the_ingested_set_by_source_file(api: LedgerClient) -> None:
    """deejay-cog's repair pass reads this to see which sheets the API has."""
    listed = api.list_sets(date_from=FIXTURE_DATE, date_to=FIXTURE_DATE, limit=200)

    assert f"{FIXTURE}.csv" in {item.source_file for item in listed}


def test_records_where_the_ingested_set_is_published(
    api: LedgerClient, unserved: dict[str, str]
) -> None:
    """music-history-cog records each set's playlist, start time and
    SwingStation link; only the fields sent change."""
    if "record_set_publishing" in unserved:
        pytest.skip(unserved["record_set_publishing"])
    listed = api.list_sets(date_from=FIXTURE_DATE, date_to=FIXTURE_DATE, limit=200)
    fixture = next(item for item in listed if item.source_file == f"{FIXTURE}.csv")

    api.record_set_publishing(
        fixture.id,
        SetPublishing(
            spotify_playlist_id=FIXTURE,
            spotify_playlist_url=f"https://open.spotify.com/playlist/{FIXTURE}",
        ),
    )
    after = api.record_set_publishing(
        fixture.id, SetPublishing(start_time=dt.time(20, 0))
    )

    assert after.id == fixture.id
    assert after.spotify_playlist_id == FIXTURE
    assert after.start_time == dt.time(20, 0)


def test_records_where_the_ingested_set_was_played(
    api: LedgerClient, unserved: dict[str, str]
) -> None:
    """music-history-cog records where each set was played; a reader that
    needs the place later reads it back instead of looking it up again."""
    if "record_set_publishing" in unserved:
        pytest.skip(unserved["record_set_publishing"])
    listed = api.list_sets(date_from=FIXTURE_DATE, date_to=FIXTURE_DATE, limit=200)
    fixture = next(item for item in listed if item.source_file == f"{FIXTURE}.csv")
    place = SetPublishing(
        location=FIXTURE,
        city="Saint Paul",
        region="MN",
        country="US",
        time_zone="America/Chicago",
        event_type="local event",
    )

    try:
        after = api.record_set_publishing(fixture.id, place)
    except KaianoApiError as exc:
        if exc.status_code != 422:
            raise
        pytest.skip("the API does not take a set's place yet")

    assert after.model_dump(include=set(place.model_fields_set)) == (
        place.model_dump(exclude_unset=True)
    )


def test_swingstation_stats_are_stored_and_read_back(
    api: LedgerClient, unserved: dict[str, str]
) -> None:
    """music-history-cog stores a stats snapshot; the wcs site reads it."""
    for name in ("ingest_swingstation_stats", "get_swingstation_stats"):
        if name in unserved:
            pytest.skip(unserved[name])

    stored = api.ingest_swingstation_stats(
        SwingStationStatsIngest(
            totals=SwingStationTotals(plays=1),
            top_songs=[SwingStationTopSong(song_id=FIXTURE, title=FIXTURE, plays=1)],
        )
    )
    latest = api.get_swingstation_stats()

    assert latest.captured_at == stored.captured_at
    assert [s.song_id for s in latest.top_songs] == [FIXTURE]


def test_lists_the_venue_aliases(api: LedgerClient, unserved: dict[str, str]) -> None:
    """music-history-cog resolves venue and event names through the alias
    list; the API seeds it (migration 137), so it is never empty."""
    if "list_venue_aliases" in unserved:
        pytest.skip(unserved["list_venue_aliases"])
    aliases = api.list_venue_aliases()
    assert aliases
    assert all(a.alias.strip() and a.venue.strip() for a in aliases)


def test_looks_up_the_ingested_track_in_the_catalog(api: LedgerClient) -> None:
    """deejay-cog asks where a file belongs; nothing is recorded by asking."""
    known = IngestTrack(play_order=1, title=FIXTURE, artist="Contract Suite")
    unknown = IngestTrack(
        play_order=2, title=f"{FIXTURE}-{uuid.uuid4().hex}", artist="Contract Suite"
    )

    found, missing = api.lookup_catalog(CatalogLookupRequest(tracks=[known, unknown]))

    assert found is not None
    assert missing is None


def test_live_plays_skip_a_play_already_recorded(api: LedgerClient) -> None:
    payload = LivePlaysIngest(
        plays=[
            LivePlayIngest(
                played_at=dt.datetime(2000, 1, 1, tzinfo=dt.UTC),
                title=FIXTURE,
                artist="Contract Suite",
            )
        ]
    )

    api.ingest_live_plays(payload)
    again = api.ingest_live_plays(payload)

    assert (again.inserted, again.skipped) == (0, 1)


def test_spotify_playlists_leave_an_unchanged_snapshot_alone(
    api: LedgerClient,
) -> None:
    # A synthetic id: this endpoint upserts by playlist id across owners,
    # so a real one would overwrite a real row.
    payload = SpotifyPlaylistsIngest(
        playlists=[
            SpotifyPlaylistIngest(
                id=FIXTURE,
                name="Contract Suite fixture",
                url=f"https://open.spotify.com/playlist/{FIXTURE}",
                uri=f"spotify:playlist:{FIXTURE}",
                snapshot_id=f"{FIXTURE}-1",
                owner_id=MACHINE_NAME,
            )
        ]
    )

    api.ingest_spotify_playlists(payload)
    again = api.ingest_spotify_playlists(payload)

    assert (again.upserted, again.unchanged) == (0, 1)


def test_tidal_playlists_leave_an_unchanged_snapshot_alone(
    api: LedgerClient,
) -> None:
    # A synthetic id, as for Spotify: the endpoint upserts by playlist id.
    payload = TidalPlaylistsIngest(
        playlists=[
            TidalPlaylistIngest(
                id=FIXTURE,
                name="Contract Suite fixture",
                url=f"https://tidal.com/playlist/{FIXTURE}",
                last_modified_at=dt.datetime(2026, 1, 1, tzinfo=dt.UTC),
                owner_id=MACHINE_NAME,
            )
        ]
    )

    api.ingest_tidal_playlists(payload)
    again = api.ingest_tidal_playlists(payload)

    assert (again.upserted, again.unchanged) == (0, 1)


# ── transcription-cog ─────────────────────────────────────────────────────


def test_transcripts_upsert_on_drive_file_id(api: LedgerClient) -> None:
    # No source is ever created from this transcript (see NOT_EXERCISED), so
    # re-posting it has nothing to demote.
    payload = WcsTranscriptCreate(
        raw_text="Contract suite fixture transcript.",
        source_filename=f"{FIXTURE}.txt",
        drive_file_id=FIXTURE,
    )

    first = api.create_wcs_transcript(payload)
    again = api.create_wcs_transcript(payload)

    assert again.id == first.id


# ── wiki-curator-cog ──────────────────────────────────────────────────────


def test_exports_the_wiki(api: LedgerClient) -> None:
    api.export_wcs_wiki()


# The curator's state. Each write upserts one fixture entry under its fixed
# key, and re-sends the document's own header as it read it, so the suite
# leaves dev's versions and model as it found them. The fixture keys match no
# statement or entity, which the curator ignores.

#: The fixture entity's id: fixed, so every run writes the same row.
FIXTURE_ID = uuid.UUID("00000000-0000-4000-8000-00000000c0de")


def test_wiki_links_upsert_and_read_back(api: LedgerClient) -> None:
    before = api.get_wcs_wiki_links()
    entry = WcsWikiLinkedStatement(
        linker_version=before.linker_version or "contract",
        model=MACHINE_NAME,
        subject_slug=FIXTURE,
        source_id=None,
        session_date=FIXTURE_DATE,
        text="Contract suite fixture statement.",
        references=[
            WcsWikiReference(
                name=FIXTURE,
                target_slug=FIXTURE,
                target_entity_id=None,
                polarity="assert",
            )
        ],
    )
    key = f"contract:{FIXTURE}"
    payload = WcsWikiLinksState(
        linker_version=before.linker_version,
        model=before.model,
        statements={key: entry},
    )

    api.put_wcs_wiki_links(payload)
    again = api.put_wcs_wiki_links(payload)
    after = api.get_wcs_wiki_links()

    assert again.written == 1
    assert after.statements[key] == entry
    assert (after.linker_version, after.model) == (before.linker_version, before.model)


def test_wiki_facets_upsert_and_read_back(api: LedgerClient) -> None:
    before = api.get_wcs_wiki_facets()
    entry = WcsWikiFacetDecision(
        parent=None,
        same=False,
        reason="Contract suite fixture decision.",
        version="contract",
        model=MACHINE_NAME,
        decided_at=FIXTURE_DATE,
    )
    payload = WcsWikiFacetsState(
        consolidator_versions=before.consolidator_versions,
        model=before.model,
        entities={FIXTURE: entry},
    )

    api.put_wcs_wiki_facets(payload)
    after = api.get_wcs_wiki_facets()

    assert after.entities[FIXTURE] == entry
    assert after.consolidator_versions == before.consolidator_versions


def test_wiki_prose_upsert_and_read_back(api: LedgerClient) -> None:
    before = api.get_wcs_wiki_prose()
    entry = WcsWikiProseEntry(
        entity_id=FIXTURE_ID,
        generator_version="contract",
        model=MACHINE_NAME,
        generated_at=FIXTURE_DATE,
        definition="Contract suite fixture definition.",
        context="",
        integrated=[f"contract:{FIXTURE}"],
        revisions=[
            WcsWikiProseRevision(
                by="llm",
                at=FIXTURE_DATE,
                model=MACHINE_NAME,
                statements=1,
                definition="Contract suite fixture definition.",
                context="",
                prose=None,
            )
        ],
    )
    payload = WcsWikiProseState(
        generator_version=before.generator_version,
        model=before.model,
        entities={FIXTURE: entry},
    )

    api.put_wcs_wiki_prose(payload)
    after = api.get_wcs_wiki_prose()

    assert after.entities[FIXTURE] == entry
    assert after.generator_version == before.generator_version


def test_wiki_pages_upsert_then_remove(api: LedgerClient) -> None:
    # Stored, then removed in the same run, so dev's wiki does not keep a
    # fixture page; a run that stops in between is tidied by the next one.
    # Reading pages back is web-facing (Clerk), so not in the catalog.
    page = WcsWikiPage(
        slug=FIXTURE,
        name="Contract suite fixture",
        kind="concept",
        definition="Contract suite fixture page.",
    )

    written = api.put_wcs_wiki_pages(WcsWikiPagesWrite(pages=[page]))
    again = api.put_wcs_wiki_pages(WcsWikiPagesWrite(pages=[page]))
    removed = api.put_wcs_wiki_pages(WcsWikiPagesWrite(remove=[FIXTURE]))

    assert (written.written, again.written) == (1, 1)
    assert again.total == written.total
    assert removed.removed == 1
    assert removed.total == written.total - 1


def test_wiki_thin_upsert_read_then_remove(api: LedgerClient) -> None:
    # Like the pages test: stored, read back, then removed in the same run.
    entry = WcsWikiThinEntity(
        slug=FIXTURE,
        name="Contract suite fixture",
        kind="concept",
        sources=1,
        references=0,
        page=FIXTURE,
        quotes=[WcsWikiThinQuote(text="Contract suite fixture quote.")],
    )

    written = api.put_wcs_wiki_thin(WcsWikiThinWrite(entities=[entry]))
    after = api.get_wcs_wiki_thin()
    removed = api.put_wcs_wiki_thin(WcsWikiThinWrite(remove=[FIXTURE]))

    assert written.written == 1
    assert next(e for e in after.entities if e.slug == FIXTURE) == entry
    assert removed.removed == 1
    assert removed.total == written.total - 1


# ── evaluator-cog, wiki-curator-cog, pipeline_status ──────────────────────


def test_evaluations_deduplicate_and_list_back(api: LedgerClient) -> None:
    # A repo and dimension of its own, so the fixture never mixes into a
    # real repository's latest findings or a real dimension's totals.
    payload = PipelineEvaluationCreate(
        run_id=FIXTURE,
        repo=MACHINE_NAME,
        dimension="contract_suite",
        severity="INFO",
        finding="Contract suite fixture finding; deduplicated after the first run.",
        source=MACHINE_NAME,
    )

    api.create_evaluation(payload)
    again = api.create_evaluation(payload)
    listed = api.list_evaluations(repo=MACHINE_NAME, run_id=FIXTURE, limit=10)

    assert again.deduplicated is True
    assert again.id in {item.id for item in listed}


# ── every cog, through pipeline_status ────────────────────────────────────


def test_sends_a_notification(api: LedgerClient) -> None:
    """Development answers an unmarked message without posting it.

    Only the suite's own result, which conftest.py sends after the run, is
    marked to be forwarded.
    """
    result = api.send_notification(
        NotifyRequest(content="Contract suite notify check.", username=MACHINE_NAME)
    )

    assert result.forwarded is False
    assert result.reason == "development_not_reported"


# ── The ledger. Last, so it sees every call above. ───────────────────────


def test_every_catalog_endpoint_is_exercised_or_explained(ledger: Ledger) -> None:
    report = ledger.report()

    print("\nexercised:", ", ".join(report.exercised))
    for name, reason in report.skipped:
        print(f"not exercised: {name} — {reason}")

    assert report.unaccounted == [], (
        "catalog endpoints neither exercised nor listed in NOT_EXERCISED: "
        f"{report.unaccounted}"
    )
