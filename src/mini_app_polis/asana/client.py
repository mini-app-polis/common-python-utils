"""HTTP client for the Asana API.

**Auth:** a single long-lived personal access token sent as
``Authorization: Bearer <token>``. No OAuth, no refresh — the token is
valid until it is revoked in the Asana UI (My Settings → Apps →
Manage Developer Apps → Personal Access Tokens).

**Scope:** this client covers what the ecosystem creates and refines
tasks with today, no more:

  - ``create_task`` — POST /tasks
  - ``find_task_by_external_id`` — GET /tasks/external:<id>
  - ``find_or_create_tag`` — GET /tags + POST /tags
  - ``list_task_names`` — GET /projects/<gid>/tasks, names only
  - ``list_sections`` — GET /projects/<gid>/sections
  - ``list_project_tasks`` — GET /projects/<gid>/tasks, with body,
    column and tags
  - ``move_task_to_section`` — POST /sections/<gid>/addTask
  - ``get_task`` — GET /tasks/<gid>, as ``list_project_tasks`` reads one
  - ``update_task`` — PUT /tasks/<gid>, name and body
  - ``add_tag`` / ``remove_tag`` — POST /tasks/<gid>/addTag and removeTag
  - ``complete_task`` / ``reopen_task`` — PUT /tasks/<gid>, completed or not
  - ``add_comment`` / ``list_comments`` — POST and GET /tasks/<gid>/stories
  - ``list_stories`` — GET /tasks/<gid>/stories, the whole history

Anything else is absent until a caller needs it: a method with no caller
is a method nothing keeps honest.

**Idempotency:** Asana stores an app-scoped ``external`` object on
every task, and a task can be addressed by it directly. That is the
whole reason a caller can ask "did I already create this?" in one
request. The Todoist client this replaces had no such lookup: it
listed the project and substring-scanned descriptions for an embedded
marker, which silently missed any task the operator had already
completed, since Todoist's list endpoint returns active tasks only.

**Env vars:**
  ASANA_ACCESS_TOKEN   — personal access token
  ASANA_WORKSPACE_ID   — workspace gid; needed only for tag resolution

Reference: https://developers.asana.com/reference/tasks
"""

from __future__ import annotations

import logging as _logging
import os
from datetime import datetime
from typing import Any
from urllib.parse import quote

import httpx

from .errors import AsanaAPIError, AsanaAuthError
from .types import AsanaSection, AsanaStory, AsanaTaskInput, AsanaTaskRecord

_log = _logging.getLogger(__name__)

#: Asana's only API version. Unlike Todoist there is no deprecated
#: predecessor to guard against.
ASANA_API_BASE = "https://app.asana.com/api/1.0"

#: Asana caps list endpoints at 100 records per page.
_PAGE_LIMIT = 100


class AsanaClient:
    """Thin Asana API wrapper.

    The access token is resolved on every request rather than captured
    at construction, so rotating ``ASANA_ACCESS_TOKEN`` in Doppler
    takes effect on the next call without restarting the process.
    """

    def __init__(
        self,
        *,
        access_token: str | None = None,
        workspace_gid: str | None = None,
        timeout: float = 30.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._access_token = access_token
        self._workspace_gid = workspace_gid
        self._http: httpx.Client = http_client or httpx.Client(timeout=timeout)
        # name (lowercased) -> tag gid. Tags are stable workspace
        # objects, so a process-lifetime cache cannot go stale in any
        # way that matters; the worst case is a tag renamed in the UI
        # mid-run, which still resolves to the right object.
        self._tag_cache: dict[str, str] = {}

    @classmethod
    def from_env(cls, **kwargs: Any) -> AsanaClient:
        """Build a client from environment variables.

        Mirrors ``KaianoApiClient.from_env`` so consumers reach for the
        same constructor across the shared library.
        """
        return cls(**kwargs)

    # ------------------------------------------------------------------
    # Credentials
    # ------------------------------------------------------------------

    def _token(self) -> str:
        token = (
            self._access_token or os.environ.get("ASANA_ACCESS_TOKEN") or ""
        ).strip()
        if not token:
            raise AsanaAuthError(
                "No Asana access token. Set ASANA_ACCESS_TOKEN in Doppler, or "
                "pass access_token= explicitly. Mint one at "
                "https://app.asana.com/0/my-apps."
            )
        return token

    def _workspace(self, path: str) -> str:
        workspace = (
            self._workspace_gid or os.environ.get("ASANA_WORKSPACE_ID") or ""
        ).strip()
        if not workspace:
            raise AsanaAPIError(
                None,
                "No Asana workspace gid. Set ASANA_WORKSPACE_ID in Doppler, or "
                "pass workspace_gid= explicitly. It is required to resolve tag "
                "names (workspace-scoped objects) and to create a task directly "
                "into a section.",
                path,
            )
        return workspace

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token()}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def create_task(self, task: AsanaTaskInput) -> str:
        """Create a task. Returns the new task's gid.

        Section placement rides on the create call via ``memberships``
        rather than a follow-up ``POST /sections/{gid}/addTask``. One
        request means the task cannot exist in the wrong column: a
        two-step version that failed on the second step would leave a
        task whose ``external_id`` makes every retry return early
        without ever moving it.

        ``memberships`` names the project and section but does not, on
        its own, satisfy Asana's rule that "every task is required to be
        created in a specific workspace… The workspace need not be set
        explicitly if you specify ``projects`` or a ``parent`` task
        instead." Sending only ``memberships`` returns 400 "You should
        specify one of workspace, parent, projects". So the section path
        sends ``workspace`` as the container and lets ``memberships``
        do the placement, rather than duplicating the project id across
        both ``projects`` and ``memberships``.
        """
        data: dict[str, Any] = {
            "name": task.name,
            "html_notes": task.html_notes,
        }
        if task.section_gid:
            data["workspace"] = self._workspace("/tasks")
            data["memberships"] = [
                {"project": task.project_gid, "section": task.section_gid}
            ]
        else:
            data["projects"] = [task.project_gid]
        if task.assignee:
            data["assignee"] = task.assignee
        if task.due_on is not None:
            data["due_on"] = task.due_on.isoformat()
        if task.tag_gids:
            data["tags"] = list(task.tag_gids)
        if task.external_id:
            data["external"] = {"gid": task.external_id}

        body = self._request("POST", "/tasks", json_payload={"data": data})
        gid = body.get("gid") if isinstance(body, dict) else None
        if not isinstance(gid, str):
            raise AsanaAPIError(
                None, f"create_task response had no gid: {body!r}", "/tasks"
            )
        return gid

    def find_task_by_external_id(self, external_id: str) -> str | None:
        """Return the gid of the task carrying ``external_id``, or None.

        Asana scopes ``external`` data to the app that wrote it, so this
        only ever finds tasks this token created. That is the desired
        behaviour for an idempotency check.

        Unlike a list-and-scan, this sees completed tasks too — a note
        already triaged and checked off will not be recreated.
        """
        path = f"/tasks/external:{quote(external_id, safe='')}"
        body = self._request("GET", path, params={"opt_fields": "gid"}, allow_404=True)
        if body is None:
            return None
        gid = body.get("gid") if isinstance(body, dict) else None
        return gid if isinstance(gid, str) else None

    def find_or_create_tag(self, name: str) -> str:
        """Resolve a tag name to its gid, creating the tag if needed.

        Asana tags are workspace objects with gids, not the free
        strings Todoist labels were, so a caller that wants to apply
        "review" has to look it up first. Results are cached for the
        life of the client.
        """
        key = name.strip().lower()
        if not key:
            raise AsanaAPIError(None, "Tag name cannot be empty.", "/tags")
        cached = self._tag_cache.get(key)
        if cached is not None:
            return cached

        workspace = self._workspace("/tags")
        offset: str | None = None
        while True:
            params: dict[str, Any] = {
                "workspace": workspace,
                "opt_fields": "name",
                "limit": _PAGE_LIMIT,
            }
            if offset:
                params["offset"] = offset
            page = self._request_envelope("GET", "/tags", params=params)
            for tag in page.get("data") or []:
                if not isinstance(tag, dict):
                    continue
                tag_name = tag.get("name")
                tag_gid = tag.get("gid")
                if isinstance(tag_name, str) and isinstance(tag_gid, str):
                    self._tag_cache.setdefault(tag_name.strip().lower(), tag_gid)
            found = self._tag_cache.get(key)
            if found is not None:
                return found
            next_page = page.get("next_page")
            offset = next_page.get("offset") if isinstance(next_page, dict) else None
            if not offset:
                break

        created = self._request(
            "POST",
            "/tags",
            json_payload={"data": {"name": name.strip(), "workspace": workspace}},
        )
        gid = created.get("gid") if isinstance(created, dict) else None
        if not isinstance(gid, str):
            raise AsanaAPIError(
                None, f"create tag response had no gid: {created!r}", "/tags"
            )
        self._tag_cache[key] = gid
        return gid

    def list_task_names(self, project_gid: str) -> list[str]:
        """Return the name of every task in a project, completed ones included.

        For a caller that mints ids from what is already on the board: an
        id is the highest one in use plus one, so a completed task still
        holds its id. The project tasks endpoint returns completed tasks
        unless ``completed_since`` is passed, which is why it is not.

        Workspace task search would answer "highest id with this prefix"
        directly, but it is a premium feature, so the board is paged.
        """
        path = f"/projects/{quote(project_gid, safe='')}/tasks"
        names: list[str] = []
        offset: str | None = None
        while True:
            params: dict[str, Any] = {"opt_fields": "name", "limit": _PAGE_LIMIT}
            if offset:
                params["offset"] = offset
            page = self._request_envelope("GET", path, params=params)
            for task in page.get("data") or []:
                if isinstance(task, dict) and isinstance(task.get("name"), str):
                    names.append(task["name"])
            next_page = page.get("next_page")
            offset = next_page.get("offset") if isinstance(next_page, dict) else None
            if not offset:
                return names

    def list_sections(self, project_gid: str) -> list[AsanaSection]:
        """Return a project's sections (board columns), in board order."""
        path = f"/projects/{quote(project_gid, safe='')}/sections"
        sections: list[AsanaSection] = []
        for record in self._paged(path, "name"):
            gid, name = record.get("gid"), record.get("name")
            if isinstance(gid, str) and isinstance(name, str):
                sections.append(AsanaSection(gid=gid, name=name))
        return sections

    def list_project_tasks(self, project_gid: str) -> list[AsanaTaskRecord]:
        """Return every task in a project, completed ones included.

        Each carries its plain-text body, its column in this project and its
        tag names: what a caller reading the board's template needs, in one
        paged listing rather than a request per task.
        """
        path = f"/projects/{quote(project_gid, safe='')}/tasks"
        tasks: list[AsanaTaskRecord] = []
        for record in self._paged(path, _TASK_FIELDS):
            task = _task_record(record, project_gid)
            if task is not None:
                tasks.append(task)
        return tasks

    def move_task_to_section(self, task_gid: str, section_gid: str) -> None:
        """Move a task to a section (column) of the project the section is in."""
        self._request(
            "POST",
            f"/sections/{quote(section_gid, safe='')}/addTask",
            json_payload={"data": {"task": task_gid}},
        )

    def set_parent(self, task_gid: str, parent_gid: str) -> None:
        """Make a task a subtask of ``parent_gid``, at the end of its subtasks."""
        self._request(
            "POST",
            f"/tasks/{quote(task_gid, safe='')}/setParent",
            json_payload={"data": {"parent": parent_gid}},
        )

    def get_task(self, task_gid: str, project_gid: str) -> AsanaTaskRecord | None:
        """One task as ``list_project_tasks`` reads it, or None if it is gone.

        ``project_gid`` picks which of its columns to report.
        """
        record = self._request(
            "GET",
            f"/tasks/{quote(task_gid, safe='')}",
            params={"opt_fields": _TASK_FIELDS},
            allow_404=True,
        )
        if not isinstance(record, dict):
            return None
        return _task_record(record, project_gid)

    def update_task(
        self,
        task_gid: str,
        *,
        name: str | None = None,
        html_notes: str | None = None,
        assignee: str | None = None,
        unassign: bool = False,
    ) -> None:
        """Change a task's name, body, assignee or any of them. Unset
        arguments are left alone.

        ``html_notes`` replaces the whole body; build it with
        :func:`~mini_app_polis.asana.rich_text.rich_text_body`.
        ``assignee`` is a user gid, an email or ``"me"``; ``unassign=True``
        clears the assignee instead. Passing both is an error.
        """
        if assignee is not None and unassign:
            raise ValueError("update_task: pass assignee or unassign, not both")
        data: dict[str, Any] = {}
        if name is not None:
            data["name"] = name
        if html_notes is not None:
            data["html_notes"] = html_notes
        if assignee is not None:
            data["assignee"] = assignee
        elif unassign:
            data["assignee"] = None
        if not data:
            return
        self._request(
            "PUT", f"/tasks/{quote(task_gid, safe='')}", json_payload={"data": data}
        )

    def complete_task(self, task_gid: str) -> None:
        """Mark a task complete. Completing a complete task is a no-op."""
        self._request(
            "PUT",
            f"/tasks/{quote(task_gid, safe='')}",
            json_payload={"data": {"completed": True}},
        )

    def reopen_task(self, task_gid: str) -> None:
        """Mark a task incomplete. Reopening an open task is a no-op."""
        self._request(
            "PUT",
            f"/tasks/{quote(task_gid, safe='')}",
            json_payload={"data": {"completed": False}},
        )

    def add_tag(self, task_gid: str, tag_name: str) -> None:
        """Put a tag on a task, by the tag's name. Adding one it has is a no-op."""
        tag_gid = self.find_or_create_tag(tag_name)
        self._request(
            "POST",
            f"/tasks/{quote(task_gid, safe='')}/addTag",
            json_payload={"data": {"tag": tag_gid}},
        )

    def remove_tag(self, task_gid: str, tag_name: str) -> None:
        """Take a tag off a task, by the tag's name."""
        tag_gid = self.find_or_create_tag(tag_name)
        self._request(
            "POST",
            f"/tasks/{quote(task_gid, safe='')}/removeTag",
            json_payload={"data": {"tag": tag_gid}},
        )

    def add_comment(self, task_gid: str, text: str) -> None:
        """Post a plain-text comment on a task."""
        self._request(
            "POST",
            f"/tasks/{quote(task_gid, safe='')}/stories",
            json_payload={"data": {"text": text}},
        )

    def list_comments(self, task_gid: str) -> list[str]:
        """The text of every comment on a task, oldest first.

        Only comments: the task's history (moves, edits, assignments) is
        left out.
        """
        path = f"/tasks/{quote(task_gid, safe='')}/stories"
        return [
            record["text"]
            for record in self._paged(path, "resource_subtype,text")
            if record.get("resource_subtype") == "comment_added"
            and isinstance(record.get("text"), str)
        ]

    def list_stories(self, task_gid: str) -> list[AsanaStory]:
        """A task's whole history, oldest first: comments, column changes
        and the rest, each with when it happened.

        A comment carries its text, and a column change the column the task
        moved to; read ``kind`` to tell them apart.
        """
        path = f"/tasks/{quote(task_gid, safe='')}/stories"
        stories: list[AsanaStory] = []
        for record in self._paged(path, _STORY_FIELDS):
            gid, kind = record.get("gid"), record.get("resource_subtype")
            if not isinstance(gid, str) or not isinstance(kind, str):
                continue
            text = record.get("text")
            section = record.get("new_section")
            section_gid = section.get("gid") if isinstance(section, dict) else None
            section_name = section.get("name") if isinstance(section, dict) else None
            stories.append(
                AsanaStory(
                    gid=gid,
                    kind=kind,
                    created_at=_timestamp(record.get("created_at")),
                    text=text
                    if kind == "comment_added" and isinstance(text, str)
                    else None,
                    section_gid=section_gid if isinstance(section_gid, str) else None,
                    section_name=section_name
                    if isinstance(section_name, str)
                    else None,
                )
            )
        return stories

    def _paged(self, path: str, opt_fields: str) -> list[dict[str, Any]]:
        """Every record of a paged list endpoint, as dicts."""
        records: list[dict[str, Any]] = []
        offset: str | None = None
        while True:
            params: dict[str, Any] = {"opt_fields": opt_fields, "limit": _PAGE_LIMIT}
            if offset:
                params["offset"] = offset
            page = self._request_envelope("GET", path, params=params)
            records.extend(r for r in page.get("data") or [] if isinstance(r, dict))
            next_page = page.get("next_page")
            offset = next_page.get("offset") if isinstance(next_page, dict) else None
            if not offset:
                return records

    # ------------------------------------------------------------------
    # HTTP
    # ------------------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        allow_404: bool = False,
    ) -> Any:
        """Issue a request and return the unwrapped ``data`` member.

        Returns ``None`` when ``allow_404`` is set and Asana answers
        404 — the one case where "not there" is an answer rather than
        a failure.
        """
        envelope = self._request_envelope(
            method,
            path,
            json_payload=json_payload,
            params=params,
            allow_404=allow_404,
        )
        if envelope is None:
            return None
        if "data" not in envelope:
            raise AsanaAPIError(
                None, f"response had no data member: {envelope!r}", path
            )
        return envelope["data"]

    def _request_envelope(
        self,
        method: str,
        path: str,
        *,
        json_payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        allow_404: bool = False,
    ) -> Any:
        """Issue a request and return the full response envelope.

        Kept separate from :meth:`_request` because paginated endpoints
        need ``next_page``, which sits beside ``data`` rather than
        inside it.
        """
        url = f"{ASANA_API_BASE}{path}"
        try:
            response = self._http.request(
                method,
                url,
                headers=self._headers(),
                json=json_payload,
                params=params,
            )
        except httpx.HTTPError as exc:
            raise AsanaAPIError(None, f"request failed: {exc}", path) from exc

        if allow_404 and response.status_code == 404:
            return None
        self._raise_for_status(response, path)

        try:
            return response.json()
        except ValueError as exc:
            raise AsanaAPIError(
                response.status_code,
                f"response was not JSON: {response.text[:200]}",
                path,
            ) from exc

    @staticmethod
    def _raise_for_status(response: httpx.Response, path: str) -> None:
        if 200 <= response.status_code < 300:
            return
        detail = _error_detail(response)
        if response.status_code in (401, 403):
            _log.error(
                "asana auth failure %s on %s: %s", response.status_code, path, detail
            )
            raise AsanaAuthError(
                f"Asana auth failure {response.status_code} on {path}: {detail}. "
                "Mint a new personal access token at "
                "https://app.asana.com/0/my-apps and rotate ASANA_ACCESS_TOKEN "
                "in Doppler."
            )
        raise AsanaAPIError(response.status_code, detail, path)


def _error_detail(response: httpx.Response) -> str:
    """Pull the human-readable message out of Asana's error envelope.

    Asana answers failures with ``{"errors": [{"message": "...", ...}]}``.
    Falls back to the raw body when the shape is not what is documented,
    which is exactly the case where the raw body is worth seeing.
    """
    try:
        body = response.json()
    except ValueError:
        return response.text[:200]
    if isinstance(body, dict):
        errors = body.get("errors")
        if isinstance(errors, list) and errors:
            messages = [
                str(e.get("message"))
                for e in errors
                if isinstance(e, dict) and e.get("message")
            ]
            if messages:
                return "; ".join(messages)
    return response.text[:200]


#: What a task listing reads of each task.
_TASK_FIELDS = ",".join(
    (
        "name",
        "notes",
        "html_notes",
        "assignee.gid",
        "completed",
        "tags.name",
        "memberships.project.gid",
        "memberships.section.gid",
        "memberships.section.name",
        "external.gid",
        "created_at",
    )
)

#: What a story listing reads of each story.
_STORY_FIELDS = "created_at,resource_subtype,text,new_section.gid,new_section.name"


def _timestamp(value: Any) -> datetime | None:
    """An Asana timestamp (``2026-10-30T01:31:43.169Z``) as a datetime, or None."""
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _task_record(record: dict[str, Any], project_gid: str) -> AsanaTaskRecord | None:
    """A task from the API's record, or None when it has no gid or name."""
    gid, name = record.get("gid"), record.get("name")
    if not isinstance(gid, str) or not isinstance(name, str):
        return None
    section_gid, section_name = _section_in(record, project_gid)
    tags = tuple(
        tag["name"]
        for tag in record.get("tags") or []
        if isinstance(tag, dict) and isinstance(tag.get("name"), str)
    )
    notes = record.get("notes")
    html_notes = record.get("html_notes")
    assignee = record.get("assignee")
    assignee_gid = assignee.get("gid") if isinstance(assignee, dict) else None
    external = record.get("external")
    external_id = external.get("gid") if isinstance(external, dict) else None
    return AsanaTaskRecord(
        gid=gid,
        name=name,
        notes=notes if isinstance(notes, str) else "",
        completed=bool(record.get("completed")),
        section_gid=section_gid,
        section_name=section_name,
        tag_names=tags,
        assignee_gid=assignee_gid if isinstance(assignee_gid, str) else None,
        html_notes=html_notes if isinstance(html_notes, str) else "",
        external_id=external_id if isinstance(external_id, str) else None,
        created_at=_timestamp(record.get("created_at")),
    )


def _section_in(
    record: dict[str, Any], project_gid: str
) -> tuple[str | None, str | None]:
    """The task's section in ``project_gid``, from its memberships."""
    for membership in record.get("memberships") or []:
        if not isinstance(membership, dict):
            continue
        project = membership.get("project")
        if not isinstance(project, dict) or project.get("gid") != project_gid:
            continue
        section = membership.get("section")
        if isinstance(section, dict):
            gid, name = section.get("gid"), section.get("name")
            return (
                gid if isinstance(gid, str) else None,
                name if isinstance(name, str) else None,
            )
    return None, None
