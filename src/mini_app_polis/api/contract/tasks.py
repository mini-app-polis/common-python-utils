"""Contract for asking the task manager to put a task on the board.

``POST /v1/tasks``. A source hands over a *draft*: what it knows about the
work, in the same shape whatever the source is. Everything that is the same
for every task — the board's template block, the task id, tags, section and
assignee — is the task manager's to add, so no source carries a copy of it.

The request is answered 202 once the job is on the queue. Nothing has been
created yet; the task manager does that afterwards, and its run report names
the task.

:class:`TaskUpdateRequest` changes a task made that way, naming it by the
same key: a comment, and optionally a move to another column.

:class:`TaskSweepRequest` asks for a sweep of the board now
(``POST /v1/tasks/sweeps``). A flag makes that sweep count as the one for
its time of day, refining or agent dispatch, whatever the clock says; every
switch and spending cap still applies.

Every request is recorded (:class:`TaskRequestRecord`), because the task's
id names its category, not its source. The task manager reports the id it minted
for a request (:class:`TaskRequestMinted`), and the owner reads the record
back by task id or external id.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .task_ids import is_minted_id

#: Where a task comes from. Each source owns one id prefix on the board, or
#: brings its own id; the task manager holds which is which.
#:
#: ``secret-rotation`` is a manual secret that is due: the secrets rotator
#: asks for a task telling a person how to rotate it.
#:
#: ``infra-apply`` is a step only a person can finish, filed by the infra
#: apply job: a new SNS alert subscription whose email must be confirmed.
#:
#: ``manual`` is a task filed by hand, from a working session: its key is
#: ``manual.<key>``, a key the session chooses so a retry files nothing new,
#: and the task manager mints its id like any other. Who works it goes in
#: the draft's labels (``cowork``, ``person``), as for every source.
#:
#: ``discord`` is a task the owner typed with ``/task`` in his Discord
#: server: its key is ``discord.<interaction id>``, so a retried command
#: files nothing new. The text goes in as typed, for refining to structure.
#:
#: ``codebase-review`` is one scheduled review of existing code, a repository
#: or the whole ecosystem: a single task holding all its results, for a
#: working session to go through. Its key names the review.
TaskSource = Literal[
    "voicenote",
    "github-issue",
    "secret-rotation",
    "infra-apply",
    "manual",
    "discord",
    "codebase-review",
]

#: A task's size, as the board's template writes it.
TaskEffort = Literal["S", "M", "L"]

#: Sources whose tasks carry an id the source already has (an issue's
#: ``repo#n``), rather than one the task manager mints.
GIVEN_ID_SOURCES: frozenset[str] = frozenset({"github-issue"})


class TaskSection(BaseModel):
    """One labelled block of the task's body, rendered below the prose."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=80)
    text: str = Field(..., min_length=1, max_length=20_000)


class TaskLink(BaseModel):
    """A link the task should carry: the audio, the issue."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1, max_length=200)
    url: str = Field(..., min_length=8, max_length=2048, pattern=r"^https://")


class TaskDraft(BaseModel):
    """What a source knows about one piece of work.

    ``title`` may be blank: a voice note can be all filler. The task manager
    then names the task for review instead of refusing it, so the work is
    not lost to a validation error. ``labels`` are tag names; they are
    ignored when ``needs_review`` is set, which applies the review tag alone.

    ``done_when``, ``constraints`` and ``effort`` fill the template's fields
    of the same names. Most sources leave them out, and the fields are left
    blank for refining. A source that knows them, because it detected the
    problem itself, sets them, so its task needs no refining to be ready.
    """

    model_config = ConfigDict(extra="forbid")

    title: str = Field(default="", max_length=500)
    where: str | None = Field(
        default=None,
        max_length=200,
        description="The system, repo or place the work happens in.",
    )
    body: str | None = Field(
        default=None,
        max_length=20_000,
        description="Prose describing the work, rendered below the template.",
    )
    done_when: str | None = Field(
        default=None,
        max_length=1000,
        description="The observable outcome that finishes the work.",
    )
    constraints: str | None = Field(
        default=None,
        max_length=1000,
        description="What the work must not do, or None when there is nothing.",
    )
    effort: TaskEffort | None = None
    sections: list[TaskSection] = Field(default_factory=list, max_length=20)
    links: list[TaskLink] = Field(default_factory=list, max_length=20)
    labels: list[str] = Field(default_factory=list, max_length=20)
    needs_review: bool = False
    due_on: date | None = None

    @model_validator(mode="after")
    def _labels_are_names(self) -> TaskDraft:
        for label in self.labels:
            if not label.strip() or len(label) > 50:
                raise ValueError("each label is a tag name of 1-50 characters")
        return self


class TaskCreateRequest(BaseModel):
    """Ask for one task.

    ``external_id`` is the source's own key for the work, prefixed with the
    source (``voicenote.<drive file id>``). The task manager looks it up
    before creating anything, so asking twice makes one task.
    """

    model_config = ConfigDict(extra="forbid")

    source: TaskSource
    external_id: str = Field(..., min_length=1, max_length=256)
    id: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
        description=(
            "The task's id, for a source that brings its own (an issue's "
            "repo#n). Refused for a source whose ids the task manager mints."
        ),
    )
    parent_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
        description=(
            "The board id of the compound task to file this one under "
            "(DTP-00012). The task manager makes it that task's subtask, "
            "numbered under it (DTP-00012-01)."
        ),
    )
    draft: TaskDraft

    @model_validator(mode="after")
    def _id_and_key_match_source(self) -> TaskCreateRequest:
        if self.parent_id is not None and not is_minted_id(self.parent_id):
            raise ValueError("parent_id must be a board task id, such as DTP-00012")
        if not self.external_id.startswith(f"{self.source}."):
            raise ValueError(f"external_id must start with {self.source}.")
        if self.source in GIVEN_ID_SOURCES:
            if not self.id:
                raise ValueError(f"{self.source} needs an id")
        elif self.id:
            raise ValueError(f"{self.source} ids are minted; send no id")
        return self


class TaskUpdateRequest(BaseModel):
    """Change a task that ``task.create`` already put on the board.

    ``external_id`` is the key the task was created under, which the task
    manager stored on it, so whatever asked for the task can name it again
    without knowing its id. It is bounded as ``TaskCreateRequest``'s is but
    not checked against a source prefix: that rule pairs the key with the
    request's ``source``, and an update has none. A key that names no task
    is the task manager's to report.

    ``comment`` is plain text, added to the task as a comment. ``section``,
    when set, is the column to move the task to, by name (``"Review"``); the
    task manager resolves it on the board.
    """

    model_config = ConfigDict(extra="forbid")

    external_id: str = Field(..., min_length=1, max_length=256)
    comment: str = Field(
        ...,
        min_length=1,
        max_length=20_000,
        description="Plain text, added to the task as a comment.",
    )
    section: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="The column to move the task to, by name; None leaves it.",
    )


class TaskCreateAccepted(BaseModel):
    """The acknowledgement. Not a result — no task exists yet."""

    accepted: bool = Field(default=True, description="The job is on the queue.")
    message_id: str = Field(
        default="", description="The queue message this request became, for tracing."
    )
    source: str = Field(..., description="The source the task came from.")
    external_id: str = Field(..., description="The source's key for the work.")


class TaskRequestMinted(BaseModel):
    """The task manager's word that a request's task exists, and its id.

    Sent after the task is created, and again when a retried request finds
    the task already made, so it is safe to send twice. A task created with
    no id yet, because nothing says which repository it is for, is sent
    without one, and again once refining has given it one.
    """

    model_config = ConfigDict(extra="forbid")

    external_id: str = Field(..., min_length=1, max_length=256)
    task_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
        description="The task's id; none while it is still to be refined.",
    )
    task_gid: str = Field(..., min_length=1, max_length=64)


class TaskRequestMintedResult(BaseModel):
    """How many recorded requests the minted id was written to."""

    updated: int = Field(..., ge=0, description="Requests now carrying the id.")


class TaskRequestRecord(BaseModel):
    """One ``POST /v1/tasks`` request, as the API recorded it.

    Kept because a task's id names its category, not where it came from: this does.
    ``draft`` is the request body exactly as it was sent. ``task_id`` and
    ``task_gid`` stay empty until the task manager reports the task made.
    """

    id: int
    source: str
    external_id: str
    principal: str = Field(..., description="Who asked: the caller's subject.")
    received_at: datetime
    draft: dict[str, Any] = Field(..., description="The request as sent.")
    task_id: str | None = None
    task_gid: str | None = None
    minted_at: datetime | None = None


class TaskSweepRequest(BaseModel):
    """Ask for a sweep of the board now.

    An empty request is the sweep the hourly schedule sends: refining and
    agent dispatch happen only if its time of day is one set for them.
    ``refine`` makes this sweep the one for ``REFINE_TIMES``, ``agents`` the
    one for ``AGENT_TIMES``. Neither turns on what is off or raises a cap.
    """

    model_config = ConfigDict(extra="forbid")

    refine: bool = Field(
        default=False,
        description="Send tasks for refining in this sweep, whatever the time.",
    )
    agents: bool = Field(
        default=False,
        description="Dispatch agents in this sweep, whatever the time.",
    )


class TaskSweepAccepted(BaseModel):
    """The sweep is on the task manager's queue. Nothing has run yet."""

    accepted: bool = Field(
        default=True, description="Always true: the sweep was enqueued."
    )
    message_id: str = Field(
        default="", description="Queue message id of the enqueued sweep."
    )
