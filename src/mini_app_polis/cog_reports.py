"""Run-report conveniences for one cog, on top of :mod:`mini_app_polis.pipeline_status`.

Every cog reports its runs the same way; what differs is its name, its
version and which counters it keeps out of the message. :class:`CogReporter`
binds those once, so a call site passes neither ``repo`` nor ``version``::

    from mini_app_polis.cog_reports import CogReporter

    from my_cog._version import __version__

    REPORTER = CogReporter(repo="my-cog", version=__version__)

    with REPORTER.run_report("my-flow", run_id=run_id) as report:
        report.ok(1)

A run asked for by a request (a queue message's ``request``) names who asked
and the request's id on every report opened while it runs: the worker wraps
the run in :func:`requested`, and :func:`name_request` puts the request on a
report as counters, so naming it never makes a quiet run notable or changes
its severity. :meth:`CogReporter.run_report` and :meth:`CogReporter.report`
do that for you.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from mini_app_polis import pipeline_status
from mini_app_polis.api.contract import QueueRequest
from mini_app_polis.pipeline_status import DeliveryReport, RunReport, Severity

__all__ = [
    "REQUEST_SECTION",
    "CogReporter",
    "current_request",
    "name_request",
    "requested",
]

#: The request that asked for the run in progress (the queue message's
#: ``request``), set by :func:`requested`; None for a run no request asked for.
_REQUEST: ContextVar[QueueRequest | None] = ContextVar(
    "mini_app_polis_run_request", default=None
)

#: The section of a run report that says who asked for the run.
REQUEST_SECTION = "Requested"


@contextmanager
def requested(request: QueueRequest | None) -> Iterator[None]:
    """Every run report named inside the block names ``request``: who asked
    for the run and the request's id. None names nothing. The previous
    request (or none) is restored when the block exits."""
    token = _REQUEST.set(request)
    try:
        yield
    finally:
        _REQUEST.reset(token)


def current_request() -> QueueRequest | None:
    """The request that asked for the run in progress, or None."""
    return _REQUEST.get()


def name_request(report: RunReport) -> None:
    """Put the run's request, when there is one, on ``report``: the caller
    (when the API knows it) and the request id. Counters, so they never
    make a quiet run notable or change its severity."""
    request = _REQUEST.get()
    if request is None:
        return
    if request.caller:
        report.count(
            "requested_by", request.caller, label="asked by {}", section=REQUEST_SECTION
        )
    report.count("request_id", request.id, label="request {}", section=REQUEST_SECTION)


@dataclass(frozen=True)
class CogReporter:
    """One cog's run reports: its ``repo`` and ``version`` bound once.

    ``repo`` is the cog's name, sent on every report and used by the API as
    the machine the message is attributed to. ``version`` is the cog's own
    ``__version__``, stamped on every message
    (:func:`~mini_app_polis.pipeline_status.stamp_version`).
    ``absorbed_counters`` are counters :meth:`post_run_finding` drops before
    they reach the message, for a cog whose call sites pass counters it does
    not want in the text; a :class:`RunReport` carries only the counters its flow
    passes to ``count()``, so there is nothing to absorb there.
    """

    repo: str
    version: str | None = None
    absorbed_counters: frozenset[str] = field(default_factory=frozenset)

    def post_run_finding(
        self,
        flow_name: str,
        severity: Severity,
        text: str | None = None,
        *,
        production_only: bool = True,
        source: str = "flow_inline",
        notable: bool = False,
        **counters: Any,
    ) -> DeliveryReport:
        """:func:`mini_app_polis.pipeline_status.post_run_finding` with this
        cog's ``repo`` and ``version``, less the absorbed counters.

        A SUCCESS report is logged rather than sent unless ``notable=True``;
        since absorbed counters never reach the message, a notable SUCCESS
        call should pass its own ``text``.
        """
        extras = {k: v for k, v in counters.items() if k not in self.absorbed_counters}
        return pipeline_status.post_run_finding(
            flow_name,
            severity,
            text,
            repo=self.repo,
            production_only=production_only,
            source=source,
            notable=notable,
            version=self.version,
            **extras,
        )

    def report(self, flow_name: str, **kwargs: Any) -> RunReport:
        """A :class:`~mini_app_polis.pipeline_status.RunReport` for this cog,
        naming the run's request (:func:`name_request`). ``kwargs`` are the
        report's other fields; ``version`` defaults to the cog's."""
        kwargs.setdefault("version", self.version)
        report = RunReport(flow_name=flow_name, repo=self.repo, **kwargs)
        name_request(report)
        return report

    @contextmanager
    def run_report(self, flow_name: str, **kwargs: Any) -> Iterator[RunReport]:
        """:func:`mini_app_polis.pipeline_status.run_report` for this cog,
        naming the run's request on the report (:func:`name_request`).
        ``kwargs`` are its other arguments; ``version`` defaults to the cog's."""
        kwargs.setdefault("version", self.version)
        with pipeline_status.run_report(flow_name, repo=self.repo, **kwargs) as report:
            name_request(report)
            yield report
