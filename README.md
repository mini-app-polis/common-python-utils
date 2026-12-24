# common-python-utils

Common Python utilities shared across Kaiano's projects.

> **Install name:** `miniapppolis-common-utils` (PyPI) &nbsp;·&nbsp; **Import namespace:** `mini_app_polis`
>
> The distribution and the import namespace differ on purpose: the published
> name is prefixed because the registry is public, while the import namespace
> is the one every consumer already writes. Install `miniapppolis-common-utils`,
> import `mini_app_polis` (for example, `from mini_app_polis.google import GoogleAPI`).

---

## Installation

Declare a version range in your `pyproject.toml` and let the lockfile carry
the exact pin:

```toml
[project]
dependencies = [
  "miniapppolis-common-utils>=8.0,<9",
]
```

Then `uv lock`. To move to a newer release, `uv lock --upgrade-package
miniapppolis-common-utils` — no edit to this file.

The base install is small: the API client, run reports, logging, settings and
the other modules every cog uses. The heavy modules each come with an extra;
add the ones your code imports:

| Extra | Module | Brings |
|---|---|---|
| `google` | `mini_app_polis.google` | google-auth, google-api-python-client, gspread |
| `calendar` | `mini_app_polis.google.CalendarFacade` | the `google` extra |
| `spotify` | `mini_app_polis.spotify` | spotipy |
| `mp3` | `mini_app_polis.mp3` | mutagen, music-tag, pyacoustid, musicbrainzngs |
| `llm` | `mini_app_polis.llm` | openai, anthropic, jsonschema |
| `activity` | `mini_app_polis.activity` | sqlalchemy |
| `testing` | `mini_app_polis.testing` | fastapi |

```toml
dependencies = [
  "miniapppolis-common-utils[google,mp3]>=8.0,<9",
]
```

Importing a module without its extra fails with `ModuleNotFoundError` naming
the missing package. Before 8.0 the Google, Spotify and MP3 packages were
installed for every consumer; a cog moving to 8.0 adds the extras for the
modules it imports.

---

## Modules

| Module | Import | Description |
|--------|--------|-------------|
| `activity.py` | `from mini_app_polis import activity` | A FastAPI service's Discord feed: committed data changes, faults, announce-on-commit, background faults (`activity` extra) |
| `api/` | `from mini_app_polis.api import KaianoApiClient` | HTTP client for internal FastAPI services |
| `api/contract/` | `from mini_app_polis.api.contract import IngestSet, ENDPOINTS` | Typed request/response models for the Kaiano API endpoints the fleet calls |
| `asana/` | `from mini_app_polis.asana import AsanaClient` | Asana task creation with external-id idempotency |
| `cog_reports.py` | `from mini_app_polis.cog_reports import CogReporter, requested` | One cog's run reports with its `repo` and `version` bound once (`CogReporter`: `post_run_finding`, `report`, `run_report`), counters it keeps out of the text, and the request that asked for the run named on every report (`requested`, `current_request`, `name_request`) |
| `config.py` | `from mini_app_polis import config` | Env-var driven shared config (Spotify, Google, VDJ) |
| `deadline.py` | `from mini_app_polis.deadline import run_deadline` | A run deadline the library's retry loops respect: no attempt starts, and no backoff is waited out, past it; `run_deadline_passed()` says when an outcome reached past it is not to be trusted; `without_run_deadline()` lifts it for cleanup |
| `discord.py` | `from mini_app_polis import discord` | Discord webhook transport: named channels, rate-limit cooldowns, environment labels, never raises |
| `doppler.py` | `from mini_app_polis.doppler import DopplerClient` | Reads and writes secrets in one Doppler config (API or CLI), and the `check-doppler-keys` console script |
| `environment.py` | `from mini_app_polis.environment import current_environment, effect_enabled` | Which environment this process is in, which outbound effects it may make, and which name an environment-specific variable is read under (`_DEV` outside production). `log_settings(settings, allowlist=None)` logs one line per effective setting at startup, with a value only for names on the allowlist (an iterable, or `SETTINGS_ALLOWLIST` when none is passed; a missing or empty list shows no values) |
| `google/` | `from mini_app_polis.google import GoogleAPI, CalendarFacade` | Drive + Sheets facade; read-only Calendar events (`calendar` extra) |
| `lambda_worker.py` | `from mini_app_polis.lambda_worker import deadline, parse_message, process_records` | A Lambda queue consumer's glue: stop before the timeout (`RunOutOfTime`), read a `{type, version, payload}` message, name failed records in `batchItemFailures` |
| `llm/` | `from mini_app_polis.llm import build_llm, LLMMessage` | OpenAI + Anthropic clients (optional extra) |
| `logger.py` | `from mini_app_polis import logger` | The fleet's logger: level from `LOGGING_LEVEL`, JSON on Railway, credential-printing libraries held at INFO |
| `mp3/` | `from mini_app_polis.mp3 import ...` | AcoustID identification, tagging, renaming; `mp3.tag.AudioTagger` tags MP3, FLAC, Ogg Vorbis, Ogg Opus, M4A, WAV and AIFF |
| `music/` | `from mini_app_polis.music import normalize_for_matching, parse_playlist, match_level` | Music data utilities: title/artist normalization; `parse_playlist` reads a DJ's song list (VirtualDJ `.m3u` and `.csv`, djay Pro set `.csv`, other `.m3u`, CSV with title and artist columns, rows pasted from DJ software, plain `Title - Artist` text) into entries plus the lines it could not read; `match_level` says how likely two title/artist pairs are one song (`exact`, `likely`, `possible`, `none`); `build_ingest_tracks` / `ingest_track` build the `IngestTrack` a set import sends and a file is looked up in the catalog by, one way for both; `VenueAliases` resolves a venue or event name ("GNDC", "DCSX Saturday") to the name it stands for, from the API's alias list (`KaianoApiClient.list_venue_aliases()`) |
| `pipeline_status.py` | `from mini_app_polis.pipeline_status import RunReport, post_findings` | Run reports to the runs channel and graded findings to the API |
| `request_metrics.py` | `from mini_app_polis.request_metrics import RequestMetricsMiddleware` | ASGI middleware publishing an API's request latency and error counts to CloudWatch |
| `sentry.py` | `from mini_app_polis.sentry import init_sentry` | Starts Sentry for a service with the fleet defaults; an empty DSN in production logs an ERROR instead of skipping silently (CD-038) |
| `spotify/` | `from mini_app_polis.spotify import SpotifyAPI` | Spotipy wrapper; adds and removes tracks in batches Spotify accepts; `get_playlist` reads one playlist in the shape `list_playlists` gives; raises `SpotifyTokenExpired` when Spotify refuses the refresh token (`invalid_grant`, not retried); every request, token refresh included, is bounded by `SPOTIFY_REQUEST_TIMEOUT_SECONDS` |
| `ssm_secrets.py` | `from mini_app_polis.ssm_secrets import load_secrets` | Loads a Lambda worker's secrets from SSM Parameter Store into the environment, at cold start and again each invocation |
| `testing.py` | `from mini_app_polis.testing import RouteLedger` | The route ledger (TEST-018): a pytest plugin that fails a whole integration run on any API route no test called, and on exemptions that outlived their reason (`testing` extra) |
| `swingstation/` | `from mini_app_polis.swingstation import SwingStationAPI` | SwingStation's Upload API on httpx (no extra), with `SWINGSTATION_API_KEY`: events and finding one by name, publishing a social set (dry run, `replace`; `already_uploaded` returns the existing sets), and `GET /stats`; waits out `rate_limited` and 503s within the run deadline, and raises `SwingStationDailyLimit` (with `retry_at`) for the 10-a-day upload limit |
| `tidal/` | `from mini_app_polis.tidal import TidalAPI` | TIDAL's official API v2 on httpx (no extra): track search with client credentials, each track with its artists, and with the owner's refresh token (`TIDAL_REFRESH_TOKEN`) playlist create, list (`owned_playlists`, with description, visibility, item count, last change and `url` for a snapshot), read one (`get_playlist`), find by name, set the description, add, read, clear and trim to a limit (oldest first), and `user_id`; raises `TidalTokenExpired` when TIDAL refuses the refresh token (`invalid_grant`, not retried) and `TidalUserTokenRequired` for a write without it; `from_env()` returns None, with a warning, when `TIDAL_CLIENT_ID` or `TIDAL_CLIENT_SECRET` is missing; requests are spaced at least `TIDAL_MIN_REQUEST_INTERVAL_SECONDS` (0.5 s) apart to stay under TIDAL's rate limit |
| `timing.py` | `from mini_app_polis import timing` | Per-invocation working vs waiting time, by service, as one CloudWatch line |
| `vdj/` | `from mini_app_polis.vdj.m3u import ParseFacade` | VirtualDJ M3U parsing |

---

## Usage

### KaianoApiClient

```python
from mini_app_polis.api import KaianoApiClient

# Set KAIANO_API_BASE_URL (KAIANO_API_BASE_URL_DEV outside production)
# and this machine's own key (deejay-cog -> DEEJAY_COG_API_KEY) in the
# environment. The machine name is what selects the key variable, and the
# key is what names this caller to the API. Without it the client falls
# back to KAIANO_API_KEY; with neither set, every call raises
# KaianoApiError before any request is sent.
client = KaianoApiClient.from_env("deejay-cog")
result = client.post("/sets", {"name": "My Set"})
```

A caller with a key of its own, rather than one read from the environment,
passes it as `api_key`, and names itself in every request with `user_agent`:

```python
client = KaianoApiClient(api_key=key, user_agent="mini-app-polis-rotate/1")
```

### Filing a task from a working session

`file-task` puts one task on the board through `POST /v1/tasks`, as the
`claude-session` machine, so the task manager stays the one writer to the
board and mints the id. Run it under Doppler in the `owner-session` project,
which holds `CLAUDE_SESSION_API_KEY`:

```bash
doppler run --project owner-session --config prd -- uv run file-task --key split-the-vault \
  --title "Split the Doppler vault" --where infra --effort M \
  --executor cowork --body "Why it matters, and links."
```

`--key` is required and becomes `manual.<key>`: choose a short slug that
names the intent, so running it again files nothing new. `--json PATH`
(or `--json -`) takes the whole draft as a `TaskDraft` instead of flags.
`--executor` (`agent`, `cowork`, `person`; default `agent`) is what the
task's `Executor:` line will say. `--parent DTP-00012` files the task under
that compound task, numbered under it (`DTP-00012-01`); `parent_id` in the
request does the same for any source. The command prints the key and the API's
answer, never the API key, and exits non-zero with one line saying why
when the draft or the request is refused.

### Task ids

`mini_app_polis.api.contract.task_ids` reads the ids the board writes, the
same way in every consumer: `is_task_id`, `prefix_of`, `parent_of`, and
`TASK_ID_PATTERN` for finding ids in text. A minted id is
`<PREFIX>-<number>` (new ones five digits, `DTP-00012`; older ones unpadded,
`MINI-1112`), a child id adds two digits under its parent (`DTP-00012-01`),
and an issue's id is `repo#n`. Minting is the task manager's alone.

### Asking for a sweep from a working session

`request-sweep` asks task-manager-cog for a sweep of the board now, through
`POST /v1/tasks/sweeps`, as the same `claude-session` machine:

```bash
doppler run --project owner-session --config prd -- uv run request-sweep --refine --agents
```

With no flags it is the sweep the hourly schedule sends, which refines and
dispatches agents only at the times set for them. `--refine` makes it the
sweep for `REFINE_TIMES` and `--agents` the one for `AGENT_TIMES`, whatever
the time of day. Neither turns on what is off or raises a spending cap. It
prints the API's answer, never the API key, and exits non-zero with one
line saying why when the request is refused. Asking twice runs two sweeps.

For the endpoints in `mini_app_polis.api.contract.ENDPOINTS`, use the typed
methods. They take the request model the API validates against and return the
envelope's `data` as the response model. `get()` and `post()` still work for
anything outside the catalog.

```python
from mini_app_polis.api.contract import TranscriptionRunRequest

accepted = client.request_transcription_run(
    TranscriptionRunRequest(mode="wcs-transcripts", drive_file_id=file_id)
)
if accepted.deduplicated:
    ...
```

The API imports these same models for its routes, so the contract has a
single definition. A response that doesn't match raises pydantic's
`ValidationError`, not `KaianoApiError`. Response models never forbid extra
fields, so a field the API adds doesn't break a cog pinned to an older
release. A test enforces this.

A link from a library file to a catalog entry of the other library (main, or
fx for FX Music) is refused with a 409 the client raises as
`OtherLibraryError`, a `KaianoApiError`.

**Retries.** A GET is retried on a lost connection, on a gateway's 502, 503
or 504, and on 429. Each wait is longer than the last (about 2 s, then 4 s,
jittered), or as long as the response's `Retry-After`, and never more than
30 s. Retrying immediately is what turned one slow wiki export into three
concurrent builds of it. A POST is retried on a lost connection, and with
the same waits on a 429 that is Cloudflare's HTML page rather than the API's
JSON: the edge's rate limit blocked it before it reached the API, so sending
it again is safe on any path. The API's own 429 is retried only for
`POST /v1/catalog/library/files` (an upsert keyed by Drive id). Inside
`run_deadline`, the client follows the same rules as the library's other
retry loops.

**Conditional reads.** `export_wcs_wiki()` keeps the last body it read and
sends its ETag back. An unchanged corpus comes back as an empty 304, and the
kept body is validated again, so each call gets a model of its own. A warm
Lambda keeps that copy between invocations. The export also gets a 120 s
timeout, since a cold build takes longer than the default 30 s.

**Refining budget stops.** When a refining run is stopped because the month's
refining budget is spent, the refiner reports the stop with
`mark_refining_budget_spent()` (`POST /v1/tasks/refinings/budget-spent`, the
task and its content fingerprint). The API stores it apart from the refining
record and returns it on each `RefiningRecord` as `budget_spent_fingerprint`.
The sweep sends a task that is not ready again when that equals the task's
current fingerprint, and the API clears the stop when a later claim for that
task and content is won. The sweep's `RefiningRecordWrite` never carries it.

**Lost refinings.** A `RefiningRecord` also says when its content was last
sent for refining with no refining back yet (`refine_sent_at`) and how many
times that content has been sent so (`refine_attempts`). The task manager sets
them when it sends and clears them when it writes an applied refining, so it
can send again content whose refining was lost.

**Contract suite.** `contract/` checks the catalog against the deployed
development API (TEST-016). It calls every endpoint through the typed methods
and fails if an endpoint is neither exercised nor listed in
`contract/harness.py`'s `NOT_EXERCISED`. It writes data, so it refuses to run
unless it has a `dev_` key and a non-production host, and it stops if the API
doesn't recognise the key as `contract-suite` (CD-033). Before anything else
it waits for the API to be awake: the development API and its database sleep
when idle, so it polls the public, database-backed `GET /v1/evaluations`
through the 5xx answers and failed connections of a wake, with a doubling
wait, until it answers (`wait_until_ready` in `contract/harness.py`, up to 3
minutes). It runs as
the canonical pipeline's `contract` stage, from `.github/workflows/ci.yml`, on
every push to `dev` and `main` and every pull request, so nothing is released
unless it passed. `.github/workflows/contract.yml` runs it again when
api-kaianolevine-com's development API is deployed (`dev-api-deployed`).
Locally:

```bash
CONTRACT_API_URL=https://dev-api.kaianolevine.com CONTRACT_SUITE_API_KEY=dev_… \
  uv run pytest contract --no-cov
```

### AsanaClient

```python
import os
from datetime import date

from mini_app_polis.asana import AsanaClient, AsanaTaskInput, link, rich_text_body

# Set ASANA_ACCESS_TOKEN (personal access token) and, if you resolve tag
# names, ASANA_WORKSPACE_ID in the environment.
client = AsanaClient.from_env()

external_id = "voicenote.1AbCdEf"

# Idempotency is a single lookup, not a list-and-scan: Asana stores an
# app-scoped `external` object on each task and lets you address the task
# by it. Completed tasks are found too, so a triaged item is never
# recreated.
if client.find_task_by_external_id(external_id) is None:
    client.create_task(
        AsanaTaskInput(
            name="Send the report",
            html_notes=rich_text_body(
                "Because it is due Friday.",
                link("https://example.com/source", "Source"),
            ),
            project_gid=os.environ["ASANA_PROJECT_GID"],
            section_gid=os.environ["ASANA_SECTION_GID"],
            assignee="me",
            due_on=date.today(),
            tag_gids=(client.find_or_create_tag("review"),),
            external_id=external_id,
        )
    )
```

Task bodies are Asana rich text, not markdown, and Asana returns 400 on
malformed markup. Compose them with `rich_text_body` / `link` /
`escape_rich_text` rather than by hand — transcripts and model output
contain `<` and `&` often enough that escaping is a correctness concern.

### Audio tags (requires `mp3` extra)

`Mp3Tagger` reads and writes MP3 tags. `AudioTagger` reads and writes the
same fields, into the same `TagSnapshot`, in every format in
`SUPPORTED_FORMATS`: MP3, FLAC, Ogg Vorbis, Ogg Opus, M4A (MP4 audio), and
the ID3 chunk of WAV and AIFF. The format is taken from the file's contents,
not its name. Only the tag block is rewritten: a file is never converted and
its audio is left as it is. On an MP3, `AudioTagger` writes exactly what
`Mp3Tagger` writes.

```python
from mini_app_polis.mp3.tag import AudioTagger, UnsupportedFile

tagger = AudioTagger()
result = tagger.write("cut.flac", {"title": "Bow", "artist": "DJ", "year": "2025"})
if isinstance(result, UnsupportedFile):
    # Left alone: result.reason is PARTIAL_DOWNLOAD (a .part file),
    # NOT_AUDIO, UNREADABLE or UNSUPPORTED_FORMAT; result.detail says more.
    ...
snapshot = tagger.read("cut.flac")  # TagSnapshot, or UnsupportedFile
fmt = tagger.detect("cut.flac")  # AudioFormat.FLAC, or UnsupportedFile
```

A file it cannot tag gets an `UnsupportedFile` back, never an exception, and
is not written; a path that does not exist raises `FileNotFoundError`.
`ensure_virtualdj_compat=True` re-saves an MP3's tag as ID3v2.3 for
VirtualDJ, as with `Mp3Tagger`, and does nothing for other formats.

BPM and the record label (`bpm`, `label`) are written and read by each
format's own key: ID3 `TBPM`/`TPUB` (MP3, WAV, AIFF), Vorbis comments
`BPM`/`LABEL` (FLAC, Ogg Vorbis, Ogg Opus) and MP4 `tmpo` plus a `LABEL`
freeform atom (M4A). Downloads still in progress (`.part`, `.crdownload`,
`.partial`) are never opened.

#### Rule profiles

A `RuleProfile` names the fields a library's files carry, whose display
rules write them out, and whether the file or the catalog wins when they
differ (deejay-cog ADR-0010). `MAIN`: the catalog wins, and the owned fields
are written as the catalog shows them. `FX`: the file wins, and its values go
up to the catalog instead. An app chooses which profile applies to which
files; a profile holds no folder ids.

```python
from mini_app_polis.mp3.tag import MAIN, apply_profile

result = apply_profile("song.flac", MAIN, catalog_values, dry_run=True)
result.to_file  # values the catalog would write over the file
result.to_catalog  # (FX) the file's values to send up
result.unsupported  # set when the file cannot be tagged; it is left alone
```

Neither profile ever empties a value: a catalog value that is missing never
clears a tag, and an empty file field never clears an entry's value.
`dry_run=True` writes nothing.

### Calendar (requires `calendar` extra)

Reads events from one Google Calendar as the fleet's service account, with
the read-only calendar scope only. The calendar is configuration, never
code: `GOOGLE_CALENDAR_ID` (or `calendar_id=`), and the owner shares that
calendar with the service account's email.

```python
from datetime import UTC, datetime, timedelta
from mini_app_polis.google import CalendarFacade

calendar = CalendarFacade.from_env()
now = datetime.now(UTC)
for event in calendar.list_events(now, now + timedelta(days=7), query="social"):
    print(event.start, event.summary, event.location)
```

Recurring events come back as single occurrences, ordered by start, without
cancelled ones. A timed event's `start` and `end` are timezone-aware
datetimes; an all-day event's are dates (`all_day=True`).

### LLM (requires `llm` extra)

```python
from mini_app_polis.llm import build_llm, LLMMessage

llm = build_llm(provider="anthropic", model="claude-3-5-sonnet-20241022")
result = llm.generate_json(
    messages=[
        LLMMessage(role="system", content="Return JSON only."),
        LLMMessage(role="user", content="Extract the artist and title."),
    ],
    json_schema={
        "type": "object",
        "properties": {
            "artist": {"type": "string"},
            "title": {"type": "string"},
        },
        "required": ["artist", "title"],
    },
)
print(result.output_json)  # {"artist": "...", "title": "..."}
```

`generate_json` reads the first JSON object in the response: stray text
before or after it (a "Here is the JSON:" line, a trailing remark, a
markdown fence) is ignored. A response with no object fails with
`LLMValidationError` quoting its start. Schema validation is unchanged.

### Sentry

```python
from mini_app_polis.sentry import init_sentry

# A Lambda handler, at import (once per cold start). Reads SENTRY_DSN_COGS.
init_sentry("watcher-cog")

# A FastAPI app, in its lifespan, from its Settings.
sentry_on = init_sentry(
    "api-kaianolevine-com",
    dsn_var="SENTRY_DSN_APIS",
    dsn=settings.SENTRY_DSN_APIS,
    integrations=[FastApiIntegration()],
    traces_sample_rate=1.0,
)
```

The environment label comes from `mini_app_polis.environment`, and the
`service` tag tells events apart in a shared project. With no DSN in
production it logs an ERROR naming the variable and the service starts
anyway; outside production, no DSN is normal and it stays quiet. Events carry
no local variables, so a key in one never reaches Sentry. It never raises, and
returns whether Sentry is on.

### Discord

```python
from mini_app_polis import discord

await discord.send_message(
    discord.CHANNEL_ERRORS,
    content="Nightly export failed",
    context="export",  # names the producer in the log line
)
```

Four channels — `default`, `errors`, `activity`, `runs` — each read from its
own `DISCORD_WEBHOOK_URL_<CHANNEL>` and falling back to `DISCORD_WEBHOOK_URL`
when that is unset, so a channel can exist in code before it exists in
Discord. Outside production, content and embed titles are prefixed
`[DEVELOPMENT]`, and mentions are off (`allowed_mentions` pings nobody), so
text a person typed cannot ping `@everyone`; `send_payload` posts a body
exactly as given instead. Every
call returns whether Discord accepted the message and never raises: failures
are logged and, if the process has initialised `sentry_sdk`, reported there.
Sends to one webhook go out one at a time, in order, paced by the
bucket Discord reports on every answer; a 429 holds that webhook (or all of
them, for a global or Cloudflare limit) and the message is sent again when
the hold ends, rather than posting through it. No hold is longer than a
minute, whatever the 429 asks for: the next message after it finds out
whether the limit is still there, and a 429 logs what Discord said. A send waits at most
`MAX_WAIT_SECS` (10 s; `max_wait=` to change it) — a burst larger than that
loses its tail, a Cloudflare 1015 drops what is sent during it — and the
first drop of an episode is reported to Sentry. `webhook_url(..., source=...)` and the `source=` argument on the send
functions read the variables from a mapping instead of the environment.
`post_webhook` is the rate-limit-aware POST underneath, for payloads this
module does not shape (GitHub events forwarded to the webhook's `/github`
suffix). See the module docstring for the rest.

### Activity feed (requires `activity` extra)

Committed data changes to `activity`, faults to `errors`, for a FastAPI
service on SQLAlchemy 2. Needs the `activity` extra:

```toml
dependencies = ["miniapppolis-common-utils[activity]>=8.0,<9"]
```

```python
from mini_app_polis import activity, discord

config = activity.ActivityConfig(
    service="api-deejaytools",  # shown in every footer
    suppressed_tables={"identity_audit_events"},
    excluded_paths=("/health", "/version"),
    # is_machine=lambda request: request.state.caller_kind == "machine",
)
# After the middleware whose status it should see, so it wraps them.
app.middleware("http")(activity.activity_middleware(config))
```

Importing the module registers the session listeners. One message per
caller and route for what they committed within `group_seconds` (a minute by
default; `0` posts each request at once), each table on one line with its
changes in words (`songs · 1 deleted`; rolled-back work reports nothing; a
bulk statement is `1 bulk write`), and one per 5xx, unhandled exception, or —
when `is_machine` is given — 4xx to a machine caller. Call
`await activity.flush_changes()` on shutdown so a burst still gathering is
posted. The actor is `request.state.caller` unless `caller=` says otherwise;
`display_name=` (sync or async) turns a person's id into a name;
`change_channel=` (caller id, is-machine → channel) gives a caller's change
summaries a channel of their own, `activity` otherwise. A fault
names the exception's type and Sentry id, never its message. Nothing is
posted outside production. A handler, or
a pure ASGI error middleware holding only the scope, can attach a reason
with `activity.record_fault_detail(request_or_scope, "...")`.

Two producers for what a request tally cannot say:

```python
# Posted when this session's transaction commits; never on rollback.
# Works in a request and in a background job with its own session.
# `title` is user-typed: mentions are off, so an "@everyone" in it stays
# text, but escape Discord markdown in it yourself if that matters.
activity.announce_on_commit(
    session, discord.CHANNEL_ACTIVITY, content=f"Song added: {title}"
)
await session.commit()

# A scheduler tick or job runner with no request around it.
except Exception as exc:
    await activity.report_fault("scheduler · drive_jobs", exc, service="api-deejaytools")
```

Delivery is fire-and-forget; `await activity.wait_for_deliveries()` lets
tests (and a shutdown) wait for it. See the module docstring for what the
listeners cannot see.

### Run deadline

```python
from mini_app_polis.deadline import RunDeadlineReached, run_deadline

# A Lambda handler: stop 30 s before the hard ceiling.
budget_s = context.get_remaining_time_in_millis() / 1000 - 30
try:
    with run_deadline(budget_s):
        run()
except RunDeadlineReached:
    ...  # stop cleanly; report a partial run
```

Inside the block, the retry loops this library owns — every Google Drive and
Sheets call, `DriveFacade.copy_file`'s wait for a new file to appear, and
Spotify's per-call retries — check the deadline between attempts. An attempt
is not started once it has passed (`RunDeadlineReached`, a `TimeoutError`,
chained from the previous error), and a backoff that would end at or past it
is skipped, re-raising the error that prompted it. An attempt already in
flight is not interrupted, so leave room for one call's own timeout. Nesting
keeps the earlier deadline; `remaining_seconds()` returns `None` when none is
set, and without one nothing changes. Past the deadline every such call fails
fast, so an outcome a caller reached there (an "empty" sheet, a "missing"
file) is not to be trusted: check `run_deadline_passed()` before acting on one.

Cleanup that must happen because the run is out of time — rolling back a
half-finished write — would be refused by the deadline that triggered it.
`without_run_deadline()` clears the deadline for its block and restores it on
exit, so that cleanup gets the ordinary retries:

```python
from mini_app_polis.deadline import without_run_deadline

with without_run_deadline():
    drive.delete_file(half_written_id)
```

Keep such blocks short: they spend the headroom between the deadline and the
hard ceiling. A `run_deadline` nested inside starts afresh and can bound the
cleanup itself.

The deadline is a `contextvars` value: `asyncio.to_thread` and new asyncio
tasks inherit it, a plain `threading.Thread` does not. See the module
docstring.

### Lambda queue consumers

```python
from mini_app_polis.api.contract import TranscriptionRunMessage
from mini_app_polis.lambda_worker import deadline, parse_message, process_records


def lambda_handler(event, context):
    def handle(record):
        message = parse_message(record["body"], TranscriptionRunMessage)
        with deadline(context, request_headroom_seconds=60):
            run(message.payload, run_id=record["messageId"])

    return process_records(event, handle)
```

`deadline` raises `RunOutOfTime` a margin (`margin_seconds`) before the
function's timeout, and sets the run deadline above `request_headroom_seconds`
earlier still. `RunOutOfTime` is a `BaseException`, so a flow's
`except Exception` cannot swallow it. `parse_message` raises
`UnprocessableMessage` for a body that is not a message of the kinds given.
`process_records` never raises, and names each failed record once. The message
kinds are in `mini_app_polis.api.contract` (`QueueMessage`, `JobMessage`).
A message the API queued for a request also carries `request` (a
`QueueRequest`: its own id, when it was asked for, and who asked); one from a
schedule has none, and is written without the key.

A run report carries the cog's build when the cog passes its own version:
`run_report(..., version=__version__)` stamps `(version=X.Y.Z)` on the text.
The version comes from the cog's `_version.py`, never from installed package
metadata, which a Lambda deploy strips.

### Run reports

A run report reads as a headline and labelled sections, one item a line,
never `name=value`:

```python
with run_report("refine-sweep", repo="task-manager-cog", run_id=run_id) as report:
    report.updated("task moved to Ready", "MINI-431 · …", link=url)
    report.count("tasks_checked", 42, label="tasks checked", section="Board")
    report.count("agent_spend_usd", "0.10", label="${} spent", section="Agent")
```

```
Run complete in 13.2s.

task moved to Ready
  ~ MINI-431 · …

Board
  42 tasks checked

Agent
  $0.10 spent
```

A counter's `label` is what it is called (with `{}` to place the value); one
with no label is read from its name. A counter with no `section` goes under
`Counts`. A run stopped by `RunOutOfTime` is headed `Stopped early …; the next
run picks up the rest` and reported once, as WARN. The footer is the severity
and the first 8 characters of the run id. Nothing is posted outside
production.

Each reason names its first few items and counts the rest. A run whose list
is what the reader came for passes `run_report(..., list_all=True)` to name
every item. A report too long for one message (Discord holds 4096 characters)
is sent as several, split between lines, so nothing is cut off; the follow-on
messages are titled `(2/3)` and so on, and their footer reads `continued`
instead of a severity, so the API counts the report as one run.

### Route ledger (requires `testing` extra)

A pytest plugin for an API's integration suite. It records the route template
of every request any test client makes and, when a run of the whole suite
ends, fails the run on a route the app registers that no test called and no
exemption names, on an exemption for a route a test now calls, and on an
exemption for a route the app no longer registers. Templates carry their
router and mount prefixes.

The extra adds only FastAPI, which every API already depends on; declare it
on the dependency the API already has:

```toml
dependencies = ["miniapppolis-common-utils[testing]>=8.0,<9"]
```

Register it from the integration suite's `conftest.py`, passing the app:

```python
from pathlib import Path

from mini_app_polis.testing import RouteLedger

from app.main import app

EXEMPT = {
    ("POST", "/v1/webhooks/stripe"): "signed by Stripe; no test can sign it",
}


def pytest_configure(config):
    RouteLedger(app, exempt=EXEMPT, suite_dir=Path(__file__).parent).register(config)
```

Every exemption needs a reason; an empty one is refused when the ledger is
built. The ledger checks only a whole run of the suite: a run that names a
test, a file or a subdirectory of `suite_dir`, deselects any test in it
(`-k`, `-m`, `--deselect`), or collects nothing from it checks nothing, and
naming `suite_dir` or a directory above it is a whole run. To decide that
another way, pass `whole_suite=lambda session: ...` instead of `suite_dir`.
A run that has already failed is not checked, nor is a run in which no test
ran (`--collect-only`, or every test deselected or skipped), and nor is a run
under pytest-xdist, whose workers each see only some of the requests.

### Logger

```python
from mini_app_polis import logger

logger.info("Starting pipeline")
logger.error("Something went wrong: %s", err)

# Or get the logger instance directly
log = logger.get_logger()
```

Set `LOGGING_LEVEL=INFO` (or DEBUG/WARNING/ERROR) in your environment.

### Timing

```python
from mini_app_polis import timing

with timing.invocation(cog="deejay", mode=mode):
    run()
```

When the block ends, one JSON line goes to stdout: wall and CPU time, the
idle share, and the waiting split by service (`google`, `spotify`,
`anthropic`, `api`, `sleep`, …). CloudWatch Logs Insights reads it as
fields (`timing.idle_pct`, `timing.wait.anthropic.ms`). See the module
docstring for how calls are attributed.

---

## Development

### Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) — Python package manager
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### First-time setup

Clone the repo and run these commands once in order:
```bash
# 1. Install all dependencies including dev and optional extras
uv sync --all-extras

# 2. Install pre-commit hooks into git
uv run pre-commit install
```

That's it. Pre-commit will now run automatically on every `git commit`.

### Daily workflow
```bash
# Run tests
uv run pytest

# Run tests with coverage detail
uv run pytest --cov=mini_app_polis --cov-report=term-missing

# Lint (auto-fix where possible)
uv run ruff check src/ tests/ --fix

# Format
uv run ruff format src/ tests/

# Type check
uv run mypy src/

# Run all pre-commit hooks manually against all files
uv run pre-commit run --all-files
```

### What pre-commit does

On every `git commit`, the following run automatically:

- **ruff** — lints and auto-fixes what it can
- **ruff-format** — formats code
- **python-check-mock-methods** — catches incorrect mock usage
- **python-use-type-annotations** — flags old-style type comments
- **gitleaks** — blocks commits that contain secrets

If any hook fails, the commit is blocked. Ruff will auto-fix in place — just `git add .` and re-commit.

### Environment variables

Tests need no secrets: `uv run pytest` runs anywhere.

Everything else reads its settings from the process environment, supplied by
[Doppler](https://docs.doppler.com/docs/install-cli). Nothing reads a `.env`
file. Once per machine, then once per clone:

```bash
brew install gnupg dopplerhq/cli/doppler
doppler login
doppler setup        # reads doppler.yaml: mini-app-polis-ecosystem / dev
```

Then run anything that needs secrets under it — the contract suite, say:

```bash
doppler run -- uv run pytest contract --no-cov
```

Local runs use the `dev` config only. `.env.example` lists the names this
library reads; the values live in Doppler. Uncommented names are required,
commented ones optional. Every repo that depends on this library gets the
`check-doppler-keys` console script, which lists any required name that
`dev` is missing (names only, never values):

```bash
uv run check-doppler-keys
```

Every variable the library reads, which module reads it, and whether it is
required is listed in [`.env.example`](.env.example). A caller's own named
API key, `<MACHINE_NAME>_API_KEY`, is derived from its machine name by
`machine_key_env_var()` (`deejay-cog` → `DEEJAY_COG_API_KEY`), so each caller
lists its own.

---

## Releasing

Releases are automated via semantic-release on push to `main`.

| Commit format | Bump | Example result |
|---|---|---|
| `fix: ...` | patch | v1.0.0 -> v1.0.1 |
| `feat: ...` | minor | v1.0.0 -> v1.1.0 |
| `feat!: ...` | major | v1.0.0 -> v2.0.0 |

**Important:** Semantic-release only recognizes [Conventional Commits](https://www.conventionalcommits.org/) format. These will NOT trigger a release:
- `breaking change: ...` - unrecognized type
- `feat: breaking change ...` - the word "breaking" in the message does not count
- Free-form messages with no type prefix

For major bumps, prefer the `BREAKING CHANGE` footer in the commit body as it is more reliably parsed than `feat!`:

```text
feat: your message here

BREAKING CHANGE: description of what changed and why it breaks
```

The footer format (`BREAKING CHANGE:` in the body) is the more battle-tested path across different versions of semantic-release. `feat!` should work per spec but has been known to behave inconsistently depending on plugin versions. Document both and lean on the footer.

## Testing a change before it is released

A change here can be used from another repository as soon as it is on this
repository's `dev`, with no release in between. On the consumer's `dev` only,
add a source to its `pyproject.toml`, leaving its dependency on
`miniapppolis-common-utils` (extras and range) as it is:

```toml
[tool.uv.sources]
miniapppolis-common-utils = { git = "https://github.com/mini-app-polis/common-python-utils", branch = "dev" }
```

Then run `uv lock`, and `uv lock --upgrade-package miniapppolis-common-utils` to pick up each
later commit here. When the change is released, remove the entry and run
`uv lock` again so the consumer is back on PyPI.

The consumer's `main`, and its promote pull request into `main`, refuse a
`uv.lock` that takes this library from git, so an entry left in stops the
promotion before an unreleased library reaches production.

---

## Import Namespace

Use `mini_app_polis` as the import namespace across all modules (for example, `from mini_app_polis.api import KaianoApiClient`).
