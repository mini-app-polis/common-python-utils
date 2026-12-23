"""The task-request contract: what a source may hand the task manager."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from mini_app_polis.api.contract import (
    GIVEN_ID_SOURCES,
    TaskCreateRequest,
    TaskDraft,
    TaskRequestMinted,
    TaskRequestRecord,
)


def _request(**overrides) -> dict:
    base = {
        "source": "voicenote",
        "external_id": "voicenote.file-1",
        "draft": {"title": "Call the venue"},
    }
    base.update(overrides)
    return base


def test_a_minted_source_needs_no_id() -> None:
    request = TaskCreateRequest.model_validate(_request())
    assert request.id is None
    assert request.draft.title == "Call the venue"


def test_a_minted_source_refuses_an_id() -> None:
    with pytest.raises(ValidationError, match="minted"):
        TaskCreateRequest.model_validate(_request(id="VN-4"))


def test_a_given_id_source_needs_its_id() -> None:
    with pytest.raises(ValidationError, match="needs an id"):
        TaskCreateRequest.model_validate(
            _request(source="github-issue", external_id="github-issue.o/r#1")
        )
    request = TaskCreateRequest.model_validate(
        _request(source="github-issue", external_id="github-issue.o/r#1", id="r#1")
    )
    assert request.id == "r#1"


def test_the_external_id_carries_its_source() -> None:
    with pytest.raises(ValidationError, match="must start with voicenote."):
        TaskCreateRequest.model_validate(_request(external_id="file-1"))


def test_an_unknown_source_is_refused() -> None:
    with pytest.raises(ValidationError):
        TaskCreateRequest.model_validate(
            _request(source="carrier-pigeon", external_id="carrier-pigeon.1")
        )


def test_a_discord_command_is_a_minted_source() -> None:
    request = TaskCreateRequest.model_validate(
        _request(
            source="discord",
            external_id="discord.1234567890",
            draft={"title": "Fix the thing", "body": "Fix the thing on the page"},
        )
    )
    assert request.source == "discord"
    assert request.id is None
    assert "discord" not in GIVEN_ID_SOURCES


def test_a_codebase_review_is_a_minted_source() -> None:
    request = TaskCreateRequest.model_validate(
        _request(source="codebase-review", external_id="codebase-review.infra.7")
    )
    assert request.source == "codebase-review"
    assert "codebase-review" not in GIVEN_ID_SOURCES


def test_a_discord_key_carries_its_source() -> None:
    with pytest.raises(ValidationError, match="must start with discord."):
        TaskCreateRequest.model_validate(
            _request(source="discord", external_id="manual.1")
        )


@pytest.mark.parametrize("parent", ["DTP-00012", "DEEJ-7", "VN-3", "UNK-00001"])
def test_a_request_may_name_its_parent_task(parent: str) -> None:
    request = TaskCreateRequest.model_validate(_request(parent_id=parent))
    assert request.parent_id == parent


@pytest.mark.parametrize("parent", ["infra#4", "dtp-12", "the big one", ""])
def test_a_parent_must_be_a_board_task_id(parent: str) -> None:
    with pytest.raises(ValidationError):
        TaskCreateRequest.model_validate(_request(parent_id=parent))


def test_no_parent_is_sent_when_none_is_given() -> None:
    request = TaskCreateRequest.model_validate(_request())
    assert "parent_id" not in request.model_dump(exclude_unset=True)


def test_a_minted_report_names_the_request_and_its_task() -> None:
    minted = TaskRequestMinted(
        external_id="discord.1", task_id="UNK-00001", task_gid="123"
    )
    assert minted.task_id == "UNK-00001"
    with pytest.raises(ValidationError):
        TaskRequestMinted.model_validate({"external_id": "discord.1"})


def test_a_task_with_no_id_yet_is_reported_without_one() -> None:
    reported = TaskRequestMinted(external_id="discord.1", task_gid="123")
    assert reported.task_id is None
    with pytest.raises(ValidationError):  # none is not the same as blank
        TaskRequestMinted(external_id="discord.1", task_id="", task_gid="123")


def test_a_request_record_keeps_the_draft_as_sent() -> None:
    record = TaskRequestRecord.model_validate(
        {
            "id": 1,
            "source": "discord",
            "external_id": "discord.1",
            "principal": "api:owner",
            "received_at": "2026-12-12T21:00:00Z",
            "draft": _request(source="discord", external_id="discord.1"),
        }
    )
    assert record.task_id is None and record.minted_at is None
    assert record.draft["draft"] == {"title": "Call the venue"}


def test_a_blank_title_is_allowed() -> None:
    """The task manager names it for review rather than losing the work."""
    assert TaskDraft(title="").title == ""


def test_links_must_be_https() -> None:
    with pytest.raises(ValidationError):
        TaskDraft(links=[{"text": "audio", "url": "http://example.com/a"}])


@pytest.mark.parametrize("label", ["", "   ", "x" * 51])
def test_labels_are_tag_names(label: str) -> None:
    with pytest.raises(ValidationError, match="tag name"):
        TaskDraft(labels=[label])


def test_unknown_fields_are_refused() -> None:
    with pytest.raises(ValidationError):
        TaskDraft.model_validate({"title": "t", "priority": "high"})


@pytest.mark.parametrize("source", ["ci", "cog-run", "conformance", "api-fault"])
def test_detected_problems_are_not_task_sources(source: str) -> None:
    with pytest.raises(ValidationError):
        TaskCreateRequest.model_validate(
            _request(source=source, external_id=f"{source}.some/key#1")
        )


def test_a_due_secret_rotation_is_a_minted_source() -> None:
    request = TaskCreateRequest.model_validate(
        _request(
            source="secret-rotation",
            external_id="secret-rotation.prd.BREVO_API_KEY.2026-10",
        )
    )
    assert request.source == "secret-rotation"
    assert request.id is None
    with pytest.raises(ValidationError, match="minted"):
        TaskCreateRequest.model_validate(
            _request(
                source="secret-rotation",
                external_id="secret-rotation.prd.BREVO_API_KEY.2026-10",
                id="ROT-1",
            )
        )


def test_an_infra_apply_task_is_a_minted_source() -> None:
    request = TaskCreateRequest.model_validate(
        _request(
            source="infra-apply",
            external_id="infra-apply.sns-subscription.alerts.me@example.com",
        )
    )
    assert request.source == "infra-apply"
    assert request.id is None
    with pytest.raises(ValidationError, match="minted"):
        TaskCreateRequest.model_validate(
            _request(
                source="infra-apply",
                external_id="infra-apply.sns-subscription.alerts.me@example.com",
                id="INF-1",
            )
        )


def test_a_task_filed_by_hand_is_a_minted_manual_source() -> None:
    request = TaskCreateRequest.model_validate(
        _request(source="manual", external_id="manual.split-the-vault")
    )
    assert request.source == "manual"
    assert request.id is None
    with pytest.raises(ValidationError, match="minted"):
        TaskCreateRequest.model_validate(
            _request(source="manual", external_id="manual.x", id="TASK-1")
        )
    with pytest.raises(ValidationError, match=r"must start with manual\."):
        TaskCreateRequest.model_validate(
            _request(source="manual", external_id="voicenote.x")
        )
    with pytest.raises(ValidationError, match=r"must start with voicenote\."):
        TaskCreateRequest.model_validate(
            _request(source="voicenote", external_id="manual.x")
        )


def test_template_fields_are_optional_and_blank_by_default() -> None:
    draft = TaskDraft(title="t")
    assert (draft.done_when, draft.constraints, draft.effort) == (None, None, None)


def test_a_source_that_knows_the_template_fields_can_set_them() -> None:
    draft = TaskDraft(
        title="t", done_when="CI passes on dev", constraints="None", effort="S"
    )
    assert (draft.done_when, draft.constraints, draft.effort) == (
        "CI passes on dev",
        "None",
        "S",
    )


@pytest.mark.parametrize("effort", ["XS", "s", "XL", ""])
def test_effort_is_one_of_the_board_sizes(effort: str) -> None:
    with pytest.raises(ValidationError):
        TaskDraft(title="t", effort=effort)
