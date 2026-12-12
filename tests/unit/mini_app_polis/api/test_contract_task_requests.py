"""The task-request record: the minted id reported back, the owner's read."""

from __future__ import annotations

from typing import Any

import pytest

from mini_app_polis.api import KaianoApiClient
from mini_app_polis.api.contract import (
    ENDPOINTS_BY_NAME,
    TaskRequestMinted,
    TaskRequestMintedResult,
    TaskRequestRecord,
)

_META = {"count": 1, "total": 1, "version": "test"}

_RECORD = {
    "id": 7,
    "source": "discord",
    "external_id": "discord.1",
    "principal": "api:owner",
    "received_at": "2026-12-12T21:00:00Z",
    "draft": {"source": "discord", "external_id": "discord.1", "draft": {}},
    "task_id": "UNK-00001",
    "task_gid": "123",
    "minted_at": "2026-12-12T21:00:05Z",
}


def _client(monkeypatch: pytest.MonkeyPatch, answer: Any) -> tuple[Any, list]:
    calls: list[tuple[str, str, Any]] = []

    def fake_post(self, path, payload):  # noqa: ARG001
        calls.append(("POST", path, payload))
        return answer

    def fake_get(self, path, params=None):  # noqa: ARG001
        calls.append(("GET", path, params))
        return answer

    monkeypatch.setattr(KaianoApiClient, "post", fake_post)
    monkeypatch.setattr(KaianoApiClient, "get", fake_get)
    return KaianoApiClient(base_url="https://example.com", api_key="k"), calls


def test_the_routes_and_their_scopes() -> None:
    minted = ENDPOINTS_BY_NAME["record_task_minted"]
    listed = ENDPOINTS_BY_NAME["list_task_requests"]
    assert (minted.method, minted.path, minted.request, minted.scope) == (
        "POST",
        "/v1/tasks/requests/minted",
        TaskRequestMinted,
        "tasks.requests.mint",
    )
    assert (listed.method, listed.path, listed.request, listed.scope) == (
        "GET",
        "/v1/tasks/requests",
        None,
        "tasks.requests.read",
    )


def test_reporting_a_minted_id_posts_it(monkeypatch: pytest.MonkeyPatch) -> None:
    client, calls = _client(monkeypatch, {"data": {"updated": 2}, "meta": _META})
    result = client.record_task_minted(
        TaskRequestMinted(external_id="discord.1", task_id="UNK-00001", task_gid="1")
    )
    assert result == TaskRequestMintedResult(updated=2)
    assert calls == [
        (
            "POST",
            "/v1/tasks/requests/minted",
            {"external_id": "discord.1", "task_id": "UNK-00001", "task_gid": "1"},
        )
    ]


def test_listing_requests_sends_only_the_filters_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, calls = _client(monkeypatch, {"data": [_RECORD], "meta": _META})
    (record,) = client.list_task_requests(task_id="UNK-00001")
    assert isinstance(record, TaskRequestRecord)
    assert record.task_id == "UNK-00001"
    client.list_task_requests(external_id="discord.1")
    client.list_task_requests()
    assert calls == [
        ("GET", "/v1/tasks/requests", {"task_id": "UNK-00001"}),
        ("GET", "/v1/tasks/requests", {"external_id": "discord.1"}),
        ("GET", "/v1/tasks/requests", None),
    ]
