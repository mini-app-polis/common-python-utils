"""Plumbing for the live contract suite: configuration and its guards, the
pre-flight identity check, and the coverage ledger.

The suite writes to the API it points at, so it runs only against the
development API, only with a development key, and one run at a time (CD-033).
Three independent guards, any one of which is enough to stop it:

  1. The key must be a development key. API keys carry no environment of
     their own, so the development contract-suite key is issued with the
     ``dev_`` prefix and anything else is refused, the way deejaytools
     refuses a Clerk key that is not ``sk_test_``.
  2. The host must not be a production host. Under kaianolevine.com only the
     hosts in ``ALLOWED_DEV_HOSTS`` are allowed, so a production host added
     later is refused without a change here.
  3. Production rejects the key before the first write. The contract-suite
     machine is declared in every environment, but only development
     configuration holds its key, so anywhere else ``/v1/identity/whoami``
     answers 401 and the suite stops there.

What the suite writes is fixed, not per-run: every payload uses the same
identifiers each time, and every endpoint it writes to upserts or
deduplicates on them. A run converges on the rows the last run left, so
there is nothing to name per run and nothing to sweep when one dies.
"""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel

from mini_app_polis.api import KaianoApiClient, KaianoApiError
from mini_app_polis.api.contract import ENDPOINTS, ENDPOINTS_BY_NAME

#: The machine this suite authenticates as. Declared in api-kaianolevine-com's
#: identity_registry; its key is CONTRACT_SUITE_API_KEY.
MACHINE_NAME = "contract-suite"

#: The production domain. Nothing under it is called except ALLOWED_DEV_HOSTS.
PRODUCTION_DOMAIN = "kaianolevine.com"

#: The only hosts under the production domain the suite may call.
ALLOWED_DEV_HOSTS = frozenset({"dev-api.kaianolevine.com"})

#: What a development contract-suite key starts with.
DEV_KEY_PREFIX = "dev_"

#: Catalog endpoints this suite deliberately does not call, and why. The
#: ledger accepts these as accounted for; every other endpoint must be called.
NOT_EXERCISED: dict[str, str] = {
    "request_deejay_run": (
        "development has no queues: deejay-dev-jobs is not provisioned, so "
        "the API cannot enqueue the run"
    ),
    "request_transcription_run": (
        "development has no queues: transcription-dev-jobs is not "
        "provisioned, so the API cannot enqueue the job"
    ),
    "release_transcription_claim": (
        "the contract-suite machine holds no transcription.claims.release "
        "scope; releasing a claim is transcription-cog's alone"
    ),
    "request_task": (
        "development has no queues: task-manager-dev-jobs.fifo is not "
        "provisioned, so the API cannot enqueue the job"
    ),
    "record_task_minted": (
        "the contract-suite machine holds no tasks.requests.mint scope, and "
        "the id is the task manager's to report"
    ),
    "list_task_requests": (
        "the task-request record is the owner's alone; the contract-suite "
        "machine holds no tasks.requests.read scope"
    ),
    "request_sweep": (
        "development has no queues: task-manager-dev-jobs.fifo is not "
        "provisioned, so the API cannot enqueue the sweep"
    ),
    "enqueue_wcs_wiki_jobs": (
        "development has no queues: wiki-curator-dev-jobs is not provisioned, "
        "so the API cannot enqueue the job"
    ),
    "request_refining": (
        "development has no queues: task-refiner-dev-jobs is not provisioned, "
        "so the API cannot enqueue the job"
    ),
    "submit_refining_proposal": (
        "development has no queues: task-manager-dev-jobs.fifo is not "
        "provisioned, so the API cannot enqueue the proposal"
    ),
    "submit_agent_result": (
        "development has no queues: task-manager-dev-jobs.fifo is not "
        "provisioned, so the API cannot enqueue the result"
    ),
    "record_rotation_event": (
        "rotation events are the only record of what was rotated, and an "
        "event cannot be deleted, so a fixture would stay in that record"
    ),
    "request_rotation": (
        "development has no queues: the rotator's queue is not provisioned, "
        "and a request that reached it would rotate a real secret"
    ),
    # Task-manager-cog's and the refiner's records, which the board is run
    # from. The contract-suite machine holds no tasks.* scope, and a fixture
    # in them would be read as a real refining, claim or agent run.
    "list_refinings": "the contract-suite machine holds no tasks.refinings scope",
    "record_refining": (
        "the contract-suite machine holds no tasks.refinings scope, and a "
        "fixture refining record would be read as a real one"
    ),
    "record_refining_run": (
        "the contract-suite machine holds no tasks.refinings scope, and a "
        "fixture run would count toward the refiner's spend"
    ),
    "refining_spend": "the contract-suite machine holds no tasks.refinings scope",
    "refining_return_rate": (
        "the contract-suite machine holds no tasks.refinings scope"
    ),
    "claim_refining": (
        "the contract-suite machine holds no tasks.refinings scope, and a "
        "fixture claim would hold a task away from the refiner"
    ),
    "release_refining_claim": (
        "the contract-suite machine holds no tasks.refinings scope"
    ),
    "mark_refining_budget_spent": (
        "the contract-suite machine holds no tasks.refinings scope, and a "
        "fixture stop would send a task to the refiner again"
    ),
    "record_agent_run": (
        "the contract-suite machine holds no tasks.agent-runs scope, and a "
        "fixture run would count toward the agent's spend"
    ),
    "list_agent_runs": "the contract-suite machine holds no tasks.agent-runs scope",
    "agent_spend": "the contract-suite machine holds no tasks.agent-runs scope",
    "fail_agent_run": (
        "the contract-suite machine holds no tasks.agent-runs scope, and a "
        "failure is reported to the board"
    ),
    # The secrets record is the rotator's and the owner's alone.
    "list_rotation_events": (
        "the contract-suite machine holds no secrets.rotation-events scope"
    ),
    "list_secret_changes": "the contract-suite machine holds no secrets.changes scope",
    "start_rotation_incident": (
        "development has no queues: the rotator's queue is not provisioned, "
        "and an incident that reached it would rotate every real secret"
    ),
    "register_rotation_incident": (
        "the contract-suite machine holds no secrets.rotation-incidents scope"
    ),
    "mark_rotation_incident_task_requested": (
        "the contract-suite machine holds no secrets.rotation-incidents scope"
    ),
    "mark_rotation_incident_switched_off": (
        "the contract-suite machine holds no secrets.rotation-incidents scope"
    ),
    "list_compromised": (
        "the contract-suite machine holds no secrets.rotation-incidents scope"
    ),
    "get_rotation_incident": (
        "the contract-suite machine holds no secrets.rotation-incidents scope"
    ),
    # The music library registry and the catalog reads and writes deejay-cog
    # makes for it. The contract-suite machine holds no catalog.library.write
    # scope, and a fixture file in the registry would be read as a real one.
    "register_library_file": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "mark_library_files_absent": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "list_library_files": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "create_library_entry": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "read_catalog_display": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "fill_up_catalog_entry": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "list_library_files_needing_sync": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "mark_library_files_synced": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "report_library_file_edited": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "report_duplicate_groups": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "report_reconcile_differences": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "list_reconcile_open_fields": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "read_reconcile_approvals": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "seed_reconcile_approvals": (
        "the contract-suite machine holds no catalog.library.write scope"
    ),
    "create_wcs_source": (
        "a source cannot be deleted and every source is in the unfiltered "
        "wiki export, so a fixture would stay in dev's wiki for good"
    ),
}


class ContractConfigError(RuntimeError):
    """The suite is not configured, or a guard refused the configuration."""


@dataclass(frozen=True)
class ContractConfig:
    api_url: str
    api_key: str

    @property
    def host(self) -> str:
        return urlsplit(self.api_url).hostname or ""


def load_config(env: Mapping[str, str] | None = None) -> ContractConfig:
    """Read and vet the suite's configuration, refusing unless guards 1 and 2 hold.

    Guard 3 needs the network and runs in :func:`preflight`.
    """
    source = os.environ if env is None else env
    api_url = (source.get("CONTRACT_API_URL") or "").strip()
    api_key = (source.get("CONTRACT_SUITE_API_KEY") or "").strip()

    missing = [
        name
        for name, value in (
            ("CONTRACT_API_URL", api_url),
            ("CONTRACT_SUITE_API_KEY", api_key),
        )
        if not value
    ]
    if missing:
        raise ContractConfigError(
            f"Contract suite not configured: set {', '.join(missing)}."
        )

    if not api_key.startswith(DEV_KEY_PREFIX):
        raise ContractConfigError(
            "Refusing to run: CONTRACT_SUITE_API_KEY is not a development key "
            f"({DEV_KEY_PREFIX}…)."
        )

    parts = urlsplit(api_url)
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or not host:
        raise ContractConfigError(
            f"Refusing to run: CONTRACT_API_URL is not a URL ({api_url!r})."
        )
    on_production_domain = host == PRODUCTION_DOMAIN or host.endswith(
        f".{PRODUCTION_DOMAIN}"
    )
    if on_production_domain and host not in ALLOWED_DEV_HOSTS:
        raise ContractConfigError(
            f"Refusing to run against {host}: the contract suite writes data."
        )

    return ContractConfig(api_url=api_url.rstrip("/"), api_key=api_key)


def preflight(client: KaianoApiClient) -> dict[str, Any]:
    """Guard 3: the API must know this key as the contract-suite machine.

    Production holds no contract-suite key, so it answers 401 here — before
    anything is written. Returns the whoami body for the run log.
    """
    try:
        body = client.get("/v1/identity/whoami")
    except KaianoApiError as exc:
        if exc.status_code == 401:
            raise ContractConfigError(
                "The API rejected the contract-suite key at /v1/identity/whoami "
                "— is CONTRACT_API_URL a development deployment, and is "
                "CONTRACT_SUITE_API_KEY set there?"
            ) from exc
        raise

    principal = body.get("principal") or {}
    if principal.get("display_name") != MACHINE_NAME:
        raise ContractConfigError(
            f"The key authenticated, but not as {MACHINE_NAME!r} "
            f"(principal: {principal!r}). Refusing to write as another caller."
        )
    return body


#: Where readiness is read: public, and answered from the database, so a 200
#: means both the API and its database are up.
READY_PATH = "/v1/evaluations?limit=1"
#: How long the suite waits for a development API that is waking from
#: Railway's sleep. Covers the API's boot, its database's boot, and a restart
#: if the API's boot gave up on the database first.
READY_DEADLINE_SECONDS = 180.0
#: The wait after the first unready answer; it doubles up to the maximum.
READY_FIRST_DELAY_SECONDS = 1.0
READY_MAX_DELAY_SECONDS = 15.0
#: One probe's own limit.
READY_PROBE_TIMEOUT_SECONDS = 30.0


def wait_until_ready(
    config: ContractConfig,
    *,
    get: Callable[..., httpx.Response] = httpx.get,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    deadline_seconds: float = READY_DEADLINE_SECONDS,
) -> int:
    """Wait until the API answers ``READY_PATH`` with 200; return the attempts.

    A development API and its database sleep when idle, and the first
    requests after a wake can fail while they boot: a 5xx (Railway's 502
    among them) or a connection that fails outright. Those are retried with
    a doubling wait. Any other answer means the API is up, and the suite
    goes on to judge it. Raises ContractConfigError once
    ``deadline_seconds`` pass without a 200.
    """
    give_up_at = clock() + deadline_seconds
    delay = READY_FIRST_DELAY_SECONDS
    attempt = 1
    while True:
        try:
            response = get(
                f"{config.api_url}{READY_PATH}", timeout=READY_PROBE_TIMEOUT_SECONDS
            )
        except httpx.TransportError as exc:
            last = f"{type(exc).__name__}: {exc}"
        else:
            if response.status_code < 500:
                return attempt
            last = f"HTTP {response.status_code}"
        remaining = give_up_at - clock()
        if remaining <= 0:
            raise ContractConfigError(
                f"{config.host} was not ready after {deadline_seconds:.0f}s "
                f"({attempt} attempts; last: {last}) at {READY_PATH}."
            )
        sleep(min(delay, remaining))
        delay = min(delay * 2, READY_MAX_DELAY_SECONDS)
        attempt += 1


_PATH_PARAMETER = re.compile(r"\{[^}]*\}")


def _route(method: str, path: str) -> tuple[str, str]:
    """A route as the catalog and the API's schema both name it, whatever
    each calls its path parameters."""
    return method.upper(), _PATH_PARAMETER.sub("{}", path)


def not_deployed(config: ContractConfig) -> dict[str, str]:
    """The catalog endpoints the development API does not serve yet, each
    with why, read from the API's own schema (``/openapi.json``).

    The API takes its models from this library, so an endpoint is released
    here before the API can serve it. Until then it is neither probed nor
    exercised; the API's next dev deploy runs this suite again, and from
    then on it is checked like every other endpoint. A route the API drops
    is not caught here, so the API checks in its own CI that it serves every
    endpoint in this catalog.
    """
    response = httpx.get(f"{config.api_url}/openapi.json", timeout=30.0)
    if response.status_code != 200:
        raise ContractConfigError(
            f"Could not read the routes {config.api_url} serves: /openapi.json "
            f"answered {response.status_code}."
        )
    served = {
        _route(method, path)
        for path, operations in response.json().get("paths", {}).items()
        for method in operations
    }
    return {
        e.name: f"not served by {config.host} yet: checked after its next deploy"
        for e in ENDPOINTS
        if _route(e.method, e.path) not in served
    }


@dataclass(frozen=True)
class LedgerReport:
    exercised: list[str]
    skipped: list[tuple[str, str]]
    unaccounted: list[str]


@dataclass
class Ledger:
    """Every catalog endpoint ends a run exercised or skipped with a reason.

    An endpoint added to the catalog with neither fails the suite, so the
    contract cannot quietly grow an edge nothing checks.
    """

    hits: set[str] = field(default_factory=set)
    skips: dict[str, str] = field(default_factory=dict)

    def hit(self, endpoint_name: str) -> None:
        self._known(endpoint_name)
        self.hits.add(endpoint_name)

    def skip(self, endpoint_name: str, reason: str) -> None:
        self._known(endpoint_name)
        self.skips[endpoint_name] = reason

    def report(self) -> LedgerReport:
        names = [e.name for e in ENDPOINTS]
        return LedgerReport(
            exercised=[n for n in names if n in self.hits],
            skipped=[
                (n, self.skips[n])
                for n in names
                if n not in self.hits and n in self.skips
            ],
            unaccounted=[
                n for n in names if n not in self.hits and n not in self.skips
            ],
        )

    @staticmethod
    def _known(endpoint_name: str) -> None:
        if endpoint_name not in ENDPOINTS_BY_NAME:
            raise KeyError(f"{endpoint_name!r} is not in the catalog")


class LedgerClient(KaianoApiClient):
    """The shared client, recording each catalog endpoint it calls.

    Recording happens in ``_call``, the one path every typed method takes,
    and only after the response has validated against the contract. So
    "exercised" means called through the same method a cog uses, and
    answered in the shape the catalog says.
    """

    def __init__(self, config: ContractConfig, ledger: Ledger) -> None:
        super().__init__(
            base_url=config.api_url,
            api_key=config.api_key,
            machine_name=MACHINE_NAME,
        )
        self.ledger = ledger

    def _call(
        self,
        endpoint_name: str,
        body: BaseModel | None = None,
        params: dict[str, Any] | None = None,
        path_params: dict[str, str] | None = None,
    ) -> Any:
        out = super()._call(endpoint_name, body, params, path_params)
        self.ledger.hit(endpoint_name)
        return out
