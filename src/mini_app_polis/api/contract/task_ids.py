"""Task ids as the board writes them, read the same way by every consumer.

A task's id leads its name (``DTP-00012 · title``). Three shapes are ids:

- a minted id, ``<PREFIX>-<number>``: a category prefix (capital letters and
  digits, starting with a letter, any length) and a number. New ids carry a
  five-digit number (``DTP-00012``); older ones are unpadded (``ROT-41``,
  ``VN-3``) and stay valid as they are.
- a child id, ``<parent id>-<two digits>``: a task filed under a compound
  task is numbered under its parent (``DTP-00012-01``, ``VN-3-01``). The
  parent may itself be a child, so a child of a child is
  ``DTP-00012-01-02``, to any depth.
- an issue's ``repo#n``, for a task a source brings its own id for.

Minting is the task manager's alone; this module only reads ids.
"""

from __future__ import annotations

import re

#: One task id, unanchored, for finding ids in text (``Blocked by``, comments).
#: Child suffixes are optional and repeat, so ``DTP-00012-01`` and
#: ``DTP-00012-01-02`` each read as one id, never as a shorter id followed by
#: ``-01``.
TASK_ID_PATTERN = r"[A-Z][A-Z0-9]*-\d+(?:-\d{2})*|[a-z0-9][a-z0-9._-]*#\d+"

_MINTED = re.compile(r"([A-Z][A-Z0-9]*)-(\d+)((?:-\d{2})*)")
_ANY = re.compile(TASK_ID_PATTERN)


def is_task_id(text: str) -> bool:
    """Whether ``text`` is exactly one task id, of any shape."""
    return _ANY.fullmatch(text) is not None


def is_minted_id(text: str) -> bool:
    """Whether ``text`` is a minted id or a child id (not an issue's repo#n)."""
    return _MINTED.fullmatch(text) is not None


def prefix_of(task_id: str) -> str | None:
    """``DTP`` for ``DTP-00012`` or any child under it; None for repo#n or a non-id."""
    match = _MINTED.fullmatch(task_id)
    return match[1] if match else None


def parent_of(task_id: str) -> str | None:
    """The id one level up: ``DTP-00012`` for ``DTP-00012-01``, ``DTP-00012-01``
    for ``DTP-00012-01-02``; None for a top-level id or a non-id."""
    match = _MINTED.fullmatch(task_id)
    if match is None or not match[3]:
        return None
    return task_id[: -len("-00")]
