"""Task ids: every shape the board writes, read the same way everywhere."""

from __future__ import annotations

import re

import pytest

from mini_app_polis.api.contract import (
    TASK_ID_PATTERN,
    is_minted_id,
    is_task_id,
    parent_of,
    prefix_of,
)


@pytest.mark.parametrize(
    "task_id",
    [
        "DTP-00012",
        "DTP-00012-01",
        "UNK-00001-01",
        "INFRA-00003",
        "OPS-417",
        "VN-3",
        "INF-2",
        "ROT-4",
        "DEEJ-7",
        "VN-3-01",
        "MINI-1110-06-01",
        "DTP-00012-01-02-03",
        "infra#4",
        "task-manager-cog#12",
    ],
)
def test_every_shape_on_the_board_is_an_id(task_id: str) -> None:
    assert is_task_id(task_id)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "dtp-12",
        "DTP-",
        "DTP-12x",
        "DTP-00012-1",
        "DTP-00012-001",
        "DTP-00012-01-1",
        "#4",
    ],
)
def test_other_text_is_not_an_id(text: str) -> None:
    assert not is_task_id(text)


def test_an_issue_is_an_id_but_not_a_minted_one() -> None:
    assert is_task_id("infra#4")
    assert not is_minted_id("infra#4")
    assert is_minted_id("DTP-00012-01")


@pytest.mark.parametrize(
    ("task_id", "prefix"),
    [
        ("DTP-00012", "DTP"),
        ("DTP-00012-01", "DTP"),
        ("MINI-1110-06-01", "MINI"),
        ("DEEJ-7", "DEEJ"),
        ("INFRA-00001", "INFRA"),
        ("infra#4", None),
        ("nonsense", None),
    ],
)
def test_the_prefix_is_read_from_any_minted_id(
    task_id: str, prefix: str | None
) -> None:
    assert prefix_of(task_id) == prefix


@pytest.mark.parametrize(
    ("task_id", "parent"),
    [
        ("DTP-00012-01", "DTP-00012"),
        ("VN-3-01", "VN-3"),
        ("DEEJ-7-12", "DEEJ-7"),
        ("MINI-1110-06-01", "MINI-1110-06"),
        ("DTP-00012-01-02-03", "DTP-00012-01-02"),
        ("DTP-00012", None),
        ("DEEJ-7", None),
        ("infra#4", None),
    ],
)
def test_a_child_names_its_parent(task_id: str, parent: str | None) -> None:
    assert parent_of(task_id) == parent


def test_finding_ids_in_text_keeps_a_child_id_whole() -> None:
    text = "Blocked by: DTP-00012-01, DEEJ-7 and infra#4"
    assert re.findall(TASK_ID_PATTERN, text) == ["DTP-00012-01", "DEEJ-7", "infra#4"]


def test_finding_ids_in_text_keeps_a_child_of_a_child_whole() -> None:
    text = "Blocked by: MINI-1110-06-01 and MINI-1110-04"
    assert re.findall(TASK_ID_PATTERN, text) == ["MINI-1110-06-01", "MINI-1110-04"]
    assert is_minted_id("MINI-1110-06-01")
