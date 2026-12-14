"""CogReporter and the run's request, on top of pipeline_status.

pipeline_status itself is tested in test_pipeline_status.py and
test_run_report.py. These tests cover what this module adds: the bound
``repo`` and ``version``, the absorbed counters, and naming the request
that asked for the run.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from mini_app_polis import pipeline_status as ps
from mini_app_polis.api.contract import QueueRequest
from mini_app_polis.cog_reports import (
    REQUEST_SECTION,
    CogReporter,
    current_request,
    name_request,
    requested,
)

VERSION = "1.2.3"
VERSION_STAMP = f"(version={VERSION})"

REPORTER = CogReporter(
    repo="example-cog",
    version=VERSION,
    absorbed_counters=frozenset({"sets_imported", "total_tracks"}),
)

REQUEST = QueueRequest.model_validate(
    {"id": "req-7", "requested_at": "2026-11-11T09:30:00Z", "caller": "watcher-cog"}
)


@pytest.fixture
def built(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """The message the library builds, with delivery stubbed out."""
    monkeypatch.setenv("KAIANO_API_BASE_URL", "https://api.example")
    with (
        patch.object(ps, "_deliver", return_value=True),
        patch.object(ps, "_build_message", wraps=ps._build_message) as post,
    ):
        yield post


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """The run reports sent, as the library's post_run_finding is called."""
    fake = MagicMock(return_value=ps.DeliveryReport(sent=1))
    monkeypatch.setattr(ps, "post_run_finding", fake)
    return fake


def test_post_run_finding_binds_repo(built: MagicMock) -> None:
    REPORTER.post_run_finding("my-flow", "SUCCESS", notable=True)

    payload = built.call_args.kwargs
    assert payload["repo"] == "example-cog"
    assert payload["flow_name"] == "my-flow"
    assert payload["severity"] == "SUCCESS"
    assert "Run completed successfully." in payload["text"]


def test_post_run_finding_drops_absorbed_counters_from_text(built: MagicMock) -> None:
    REPORTER.post_run_finding(
        "my-flow",
        "SUCCESS",
        notable=True,
        sets_imported=3,
        total_tracks=42,
        ingest_attempted=1,
    )

    text = built.call_args.kwargs["text"]
    assert "sets imported" not in text
    assert "total tracks" not in text
    assert "1 ingest attempted" in text


def test_post_run_finding_absorbs_nothing_by_default(built: MagicMock) -> None:
    CogReporter(repo="example-cog").post_run_finding(
        "f", "WARN", text="bad", sets_imported=3
    )

    assert "3 sets imported" in built.call_args.kwargs["text"]


def test_post_run_finding_production_only_false_does_not_send(
    built: MagicMock,
) -> None:
    REPORTER.post_run_finding("f", "SUCCESS", production_only=False)

    built.assert_not_called()


def test_post_run_finding_forwards_source(built: MagicMock) -> None:
    REPORTER.post_run_finding("f", "WARN", text="bad", source="flow_hook")

    assert built.call_args.kwargs["source"] == "flow_hook"


def test_post_run_finding_warn_includes_extras_and_stamps_version(
    built: MagicMock,
) -> None:
    REPORTER.post_run_finding(
        "f", "WARN", text="Completed with issues", spotify_failed=2
    )

    assert built.call_args.kwargs["text"] == (
        f"Completed with issues {VERSION_STAMP}\n\nCounts\n  2 spotify failed"
    )


def test_post_run_finding_stamps_the_version_once(built: MagicMock) -> None:
    REPORTER.post_run_finding("f", "SUCCESS", notable=True)

    text = built.call_args.kwargs["text"]
    assert text.count("(version=") == 1
    assert VERSION_STAMP in text


def test_post_run_finding_goes_to_notify_as_the_cog(monkeypatch) -> None:
    monkeypatch.setenv("KAIANO_API_BASE_URL", "https://api.example")
    client = MagicMock()
    with patch(
        "mini_app_polis.api.KaianoApiClient.from_env", return_value=client
    ) as from_env:
        REPORTER.post_run_finding("f", "SUCCESS", notable=True)

    from_env.assert_called_once_with(machine_name="example-cog")
    client.send_notification.assert_called_once()
    client.create_evaluation.assert_not_called()


def test_post_run_finding_swallows_delivery_errors(monkeypatch) -> None:
    monkeypatch.setenv("KAIANO_API_BASE_URL", "https://api.example")
    with patch.object(ps, "_deliver", side_effect=RuntimeError("boom")) as deliver:
        result = REPORTER.post_run_finding("f", "SUCCESS", notable=True)

    assert result.failed == 1
    assert result.sent == 0
    deliver.assert_called_once()


def test_report_carries_the_cogs_repo_and_version() -> None:
    report = REPORTER.report("f", run_id="m-0")

    assert (report.repo, report.version, report.run_id) == (
        "example-cog",
        VERSION,
        "m-0",
    )


def test_report_send_carries_the_version(built: MagicMock) -> None:
    report = REPORTER.report("f")
    report.ok()
    report.send(notable=True)

    assert built.call_args.kwargs["text"].endswith(VERSION_STAMP)


def test_run_report_sends_as_the_cog(sent: MagicMock) -> None:
    with REPORTER.run_report("f", run_id="m-0") as report:
        report.ok(1)

    sent.assert_called_once()
    assert sent.call_args.kwargs["repo"] == "example-cog"
    assert sent.call_args.kwargs["version"] == VERSION
    assert sent.call_args.kwargs["run_id"] == "m-0"


def test_reports_name_the_caller_and_request_id(sent: MagicMock) -> None:
    with requested(REQUEST):
        with REPORTER.run_report("f") as report:
            report.ok(1)
        REPORTER.report("g").send(notable=True)

    assert sent.call_count == 2
    for call in sent.call_args_list:
        assert call.kwargs["requested_by"] == "watcher-cog"
        assert call.kwargs["request_id"] == "req-7"
        assert call.kwargs["counter_sections"]["request_id"] == REQUEST_SECTION
    # Naming the request never makes a quiet run notable.
    assert sent.call_args_list[0].kwargs["notable"] is False


def test_a_request_without_a_caller_names_its_id_only(sent: MagicMock) -> None:
    request = REQUEST.model_copy(update={"caller": None})
    with requested(request), REPORTER.run_report("f") as report:
        report.ok(1)

    assert sent.call_args.kwargs["request_id"] == "req-7"
    assert "requested_by" not in sent.call_args.kwargs


def test_a_run_without_a_request_names_none(sent: MagicMock) -> None:
    with REPORTER.run_report("f") as report:
        report.ok(1)

    assert "requested_by" not in sent.call_args.kwargs
    assert "request_id" not in sent.call_args.kwargs


def test_the_request_is_named_only_inside_its_block() -> None:
    assert current_request() is None
    with requested(REQUEST):
        assert current_request() is REQUEST
        with requested(None):
            assert current_request() is None
        assert current_request() is REQUEST
    assert current_request() is None


def test_name_request_puts_the_request_on_any_report() -> None:
    report = ps.RunReport(flow_name="f", repo="example-cog")
    with requested(REQUEST):
        name_request(report)

    assert report.counters["requested_by"] == "watcher-cog"
    assert report.counters["request_id"] == "req-7"
