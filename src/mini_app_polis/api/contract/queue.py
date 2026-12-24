"""The messages the API puts on a cog's job queue.

Every message is one envelope, ``{type, version, payload}``:
:class:`QueueMessage`. ``type`` says what the message asks for, ``version``
is the schema version of the envelope and its payload, and ``payload`` is
the job. A consumer refuses a version it does not speak rather than
misreading it, which is what makes a producer and consumer safe to deploy
in either order.

Each kind of message is a :class:`QueueMessage` with its own ``type`` and a
typed payload. :data:`JobMessage` is all of them, as a union discriminated
on ``type``; :func:`mini_app_polis.lambda_worker.parse_message` reads one
body as the kinds a consumer accepts.

Each cog has its own queue, so a type a consumer does not accept is a
producer bug, not a message for someone else.
"""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Any, ClassVar, Generic, Literal, TypeVar

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    model_serializer,
)

from .agent_runs import AgentRun
from .refinings import RefiningJobRequest, RefiningProposal
from .secret_rotations import (
    _INCIDENT_ID,
    REPORTED_MAX,
    ReportedEntry,
    RotationConfig,
    RotationRequest,
)
from .tasks import TaskCreateRequest, TaskUpdateRequest
from .wcs_wiki import WcsWikiJob

#: The schema version every message kind is on today.
QUEUE_MESSAGE_VERSION = 1

P = TypeVar("P")


class QueueRequest(BaseModel):
    """The request that asked for a message: its own id, when, and who asked.

    The API adds it to a message queued from a route, so two triggers of one
    job are two messages, and a run report can say who asked.
    """

    id: str = Field(..., description="This request's own id.")
    requested_at: dt.datetime = Field(..., description="When it was asked for.")
    caller: str | None = Field(
        default=None, description="Who asked, when the API knows."
    )


class QueueMessage(BaseModel, Generic[P]):
    """One message on a job queue: ``{type, version, payload}``.

    A subclass names one kind: its ``type`` as a ``Literal``, its payload
    model, and the version it speaks as ``VERSION``. A message queued from a
    request also carries ``request``; one from a schedule has none.
    """

    VERSION: ClassVar[int] = QUEUE_MESSAGE_VERSION

    type: str = Field(..., description="What the message asks for.")
    version: int = Field(
        default=QUEUE_MESSAGE_VERSION,
        description="Schema version of the envelope and its payload.",
    )
    payload: P = Field(..., description="The job.")
    request: QueueRequest | None = Field(
        default=None, description="The request that asked for it, if any."
    )

    @model_serializer(mode="wrap")
    def _no_request_left_out(self, handler: SerializerFunctionWrapHandler) -> Any:
        """A message with no request is written without the key, so its body
        is the ``{type, version, payload}`` it was before the field existed."""
        data = handler(self)
        if self.request is None and isinstance(data, dict):
            data.pop("request", None)
        return data

    @classmethod
    def message_type(cls) -> str:
        """The ``type`` this kind carries."""
        return str(cls.model_fields["type"].default)


# -- payloads that have no model of their own elsewhere ------------------------


class TranscriptionRunPayload(BaseModel):
    """One run of transcription-cog: one file in one mode, the cleanup
    sweep, or one note written on the site."""

    mode: str = Field(..., description="What to run; this routes the job.")
    drive_file_id: str | None = Field(
        default=None, description="The file, for a mode that takes one."
    )
    note: dict[str, str] | None = Field(
        default=None,
        description="wcs-note: the note, with id, date, instructor, title and text.",
    )


class DeejayRunPayload(BaseModel):
    """One run of deejay-cog's router, in one mode."""

    mode: str = Field(..., description="What to run; this routes the job.")


class EvaluationRepositoryPayload(BaseModel):
    """One repository to evaluate.

    A release-triggered evaluation carries the repository and what the
    caller supplied; one repository within a fleet pass also carries its
    services, its monorepo and the pass's pinned standards version.
    """

    repo: str = Field(..., description="Repository name.")
    ref: str = Field(..., description="Git ref to evaluate.")
    org: str = Field(..., description="GitHub organisation.")
    mode: str = Field(..., description="Which checks run.")
    repo_id: str | None = Field(default=None, description="Registry id.")
    run_id: str | None = Field(default=None, description="The run or pass.")
    services: list[dict[str, Any]] | None = Field(
        default=None, description="Fleet pass: the services the repository carries."
    )
    monorepo: dict[str, Any] | None = Field(
        default=None, description="Fleet pass: the monorepo record."
    )
    standards_version: str | None = Field(
        default=None, description="Fleet pass: the catalog version it pinned."
    )


class EvaluationIntrospectionPayload(BaseModel):
    """The checks scoped to no repository."""

    run_id: str = Field(..., description="This run.")
    pass_run_id: str | None = Field(
        default=None, description="A fleet pass for the checks that grade one."
    )
    standards_version: str | None = Field(
        default=None, description="The catalog version to grade against."
    )


# -- the message kinds -----------------------------------------------------------


class TranscriptionRunMessage(QueueMessage[TranscriptionRunPayload]):
    """``transcription.run`` on transcription-cog's queue."""

    type: Literal["transcription.run"] = "transcription.run"


class DeejayRunMessage(QueueMessage[DeejayRunPayload]):
    """``deejay.run`` on deejay-cog's queue."""

    type: Literal["deejay.run"] = "deejay.run"


class EvaluationRepositoryMessage(QueueMessage[EvaluationRepositoryPayload]):
    """``evaluation.repository`` on evaluator-cog's queue."""

    type: Literal["evaluation.repository"] = "evaluation.repository"


class EvaluationIntrospectionMessage(QueueMessage[EvaluationIntrospectionPayload]):
    """``evaluation.introspection`` on evaluator-cog's queue."""

    type: Literal["evaluation.introspection"] = "evaluation.introspection"


class WikiJobMessage(QueueMessage[WcsWikiJob]):
    """``wiki.job`` on wiki-curator-cog's queue."""

    type: Literal["wiki.job"] = "wiki.job"


class TaskRefineMessage(QueueMessage[RefiningJobRequest]):
    """``task.refine`` on task-refiner-cog's queue."""

    type: Literal["task.refine"] = "task.refine"


class TaskRefineProposalMessage(QueueMessage[RefiningProposal]):
    """``task.refine-proposal`` on task-manager-cog's queue."""

    type: Literal["task.refine-proposal"] = "task.refine-proposal"


class TaskCreateMessage(QueueMessage[TaskCreateRequest]):
    """``task.create`` on task-manager-cog's queue."""

    type: Literal["task.create"] = "task.create"


class TaskUpdateMessage(QueueMessage[TaskUpdateRequest]):
    """``task.update`` on task-manager-cog's queue."""

    type: Literal["task.update"] = "task.update"


class TaskAgentResultMessage(QueueMessage[AgentRun]):
    """``task.agent-result`` on task-manager-cog's queue."""

    type: Literal["task.agent-result"] = "task.agent-result"


class TaskSweepPayload(BaseModel):
    """What a sweep was asked to do beyond its schedule.

    A scheduled sweep carries nothing, so both flags are false. A sweep asked
    for on demand (:class:`~.tasks.TaskSweepRequest`) may set ``refine`` to
    count as the one for ``REFINE_TIMES`` and ``agents`` as the one for
    ``AGENT_TIMES``. Neither turns on what is off or raises a cap.
    """

    refine: bool = Field(default=False, description="Refine whatever the time.")
    agents: bool = Field(
        default=False, description="Dispatch agents whatever the time."
    )


class TaskSweepMessage(QueueMessage[TaskSweepPayload]):
    """``task.sweep`` on task-manager-cog's queue, from its own schedule or
    asked for through the API.

    The schedule sends ``{type, version}`` with no payload, so the payload is
    optional here: a sweep with no flags may leave it out.
    """

    type: Literal["task.sweep"] = "task.sweep"
    payload: TaskSweepPayload = Field(
        default_factory=TaskSweepPayload,
        description="The flags the sweep was asked for; may be omitted.",
    )


class RotationJobMessage(QueueMessage[RotationRequest]):
    """``rotation.job`` on rotator-cog's queue: rotate one secret in
    one config, now."""

    type: Literal["rotation.job"] = "rotation.job"


class RotationSweepPayload(BaseModel):
    """A scheduled sweep of one config: rotate every secret that is due."""

    model_config = ConfigDict(extra="forbid")

    config: RotationConfig


class RotationSweepMessage(QueueMessage[RotationSweepPayload]):
    """``rotation.sweep`` on rotator-cog's queue, from its daily
    schedule, once per config."""

    type: Literal["rotation.sweep"] = "rotation.sweep"


class RotationIncidentPayload(BaseModel):
    """An incident to expand: every inventory secret, compromised, or only
    the ``reported`` ones when the incident names them."""

    model_config = ConfigDict(extra="forbid")

    incident_id: str = Field(..., pattern=_INCIDENT_ID)
    #: The secrets the incident covers, and no others. None: every secret.
    #: Left out of the serialized form when unset, so a rotator on a release
    #: from before named incidents (which forbids the field) reads an
    #: incident over every secret, and refuses one that names some.
    reported: list[ReportedEntry] | None = Field(
        default=None, min_length=1, max_length=REPORTED_MAX
    )

    @model_serializer(mode="wrap")
    def _omit_none_reported(self, handler: SerializerFunctionWrapHandler) -> Any:
        data = handler(self)
        if isinstance(data, dict) and data.get("reported") is None:
            data.pop("reported", None)
        return data


class RotationIncidentMessage(QueueMessage[RotationIncidentPayload]):
    """``rotation.incident`` on rotator-cog's queue, from the API: register
    the incident's entries, queue a compromised ``rotation.job`` for each
    secret the rotator rotates, and ask for a task for every other."""

    type: Literal["rotation.incident"] = "rotation.incident"


#: Every message kind, discriminated on ``type``.
JobMessage = Annotated[
    TranscriptionRunMessage
    | DeejayRunMessage
    | EvaluationRepositoryMessage
    | EvaluationIntrospectionMessage
    | WikiJobMessage
    | TaskRefineMessage
    | TaskRefineProposalMessage
    | TaskCreateMessage
    | TaskUpdateMessage
    | TaskAgentResultMessage
    | TaskSweepMessage
    | RotationJobMessage
    | RotationSweepMessage
    | RotationIncidentMessage,
    Field(discriminator="type"),
]

__all__ = [
    "QUEUE_MESSAGE_VERSION",
    "DeejayRunMessage",
    "DeejayRunPayload",
    "EvaluationIntrospectionMessage",
    "EvaluationIntrospectionPayload",
    "EvaluationRepositoryMessage",
    "EvaluationRepositoryPayload",
    "JobMessage",
    "QueueMessage",
    "QueueRequest",
    "RotationIncidentMessage",
    "RotationIncidentPayload",
    "RotationJobMessage",
    "RotationSweepMessage",
    "RotationSweepPayload",
    "TaskAgentResultMessage",
    "TaskCreateMessage",
    "TaskRefineMessage",
    "TaskRefineProposalMessage",
    "TaskSweepMessage",
    "TaskSweepPayload",
    "TaskUpdateMessage",
    "TranscriptionRunMessage",
    "TranscriptionRunPayload",
    "WikiJobMessage",
]
