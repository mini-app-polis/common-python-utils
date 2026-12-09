from __future__ import annotations

import html
import json
import re

#: Status codes a proxy in front of the API answers with while nothing
#: behind it is serving: a deploy swap, a crash-restart, an edge incident.
#: 520-524 are Cloudflare's own: the hop from its edge to the origin failed
#: (520 an empty or reset response, 521 refused, 522 connect timeout, 523
#: unreachable, 524 read timeout). A 520 can arrive for a request the API
#: answered 200 — the answer was lost on the way back — so it is no verdict
#: from the API and a GET is safe to send again.
_UNAVAILABLE_STATUSES = frozenset({502, 503, 504, 520, 521, 522, 523, 524})


class KaianoApiError(Exception):
    """Represent an HTTP failure returned by a Kaiano API endpoint."""

    def __init__(self, status_code: int, message: str, path: str):
        self.status_code = status_code
        self.message = message
        self.path = path
        super().__init__(f"KaianoApiError {status_code} on {path}: {message}")


class ApiUnavailable(KaianoApiError):
    """The API could not be reached; the request never got an answer from it.

    Raised when every connection attempt failed, when a proxy answers 502,
    503 or 504 (or Cloudflare one of its 520-524), and when Railway's edge answers for a domain with no running
    deployment behind it. That last one is a 404 — "Application not found" —
    and indistinguishable by status alone from a route the API does not have,
    which is a bug and should stay loud. The body tells them apart: the API's
    own errors are an ``{"error": {...}}`` envelope, the edge's is not.

    A subclass, so every ``except KaianoApiError`` in the fleet still catches
    it. Catch this one first where "try again later" is the right answer.
    """


class OtherLibraryError(KaianoApiError):
    """The API refused to link a library file to an entry of the other library.

    A file links only to an entry of its own library (main, or fx for FX
    Music); a link across them is a 409 with the code ``other_library``. A
    subclass, so ``except KaianoApiError`` still catches it.
    """


def _error_code(body: str) -> str | None:
    """The ``code`` of the API's ``{"error": {...}}`` envelope, if it is one."""
    try:
        parsed = json.loads(body)
    except ValueError:
        return None
    error = parsed.get("error") if isinstance(parsed, dict) else None
    code = error.get("code") if isinstance(error, dict) else None
    return code if isinstance(code, str) else None


def is_edge_not_found(status_code: int, body: str) -> bool:
    """Whether a response is Railway's edge saying no deployment is serving."""
    if status_code != 404:
        return False
    try:
        parsed = json.loads(body)
    except ValueError:
        return False
    return (
        isinstance(parsed, dict)
        and "error" not in parsed
        and parsed.get("message") == "Application not found"
    )


#: The most of a body that is not the API's JSON an error message keeps.
_MAX_BODY_CHARS = 300

_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
#: Cloudflare's error pages name the request: "Ray ID: <strong>a4c9…</strong>".
_RAY_ID = re.compile(r"Ray ID:\s*(?:<[^>]+>\s*)*([0-9a-f]{12,})", re.IGNORECASE)


def _is_html(text: str) -> bool:
    """Whether a stripped body is an HTML page, not the API's JSON."""
    return "<html" in text[:500].lower() or text[:15].lower().startswith("<!doctype")


def is_edge_rate_limited(status_code: int, body: str) -> bool:
    """Whether a 429 is Cloudflare's page rather than the API's own answer.

    Cloudflare's api-per-ip-burst rule blocks with a 429 and an HTML page,
    before the request reaches the API, so the request did nothing and
    sending it again is safe on any path. The API's own 429 is a JSON
    envelope and means it did see the request.
    """
    if status_code != 429:
        return False
    text = body.strip()
    return bool(text) and text[0] not in "{[" and _is_html(text)


def summarize_body(body: str) -> str:
    """A response body short enough for an exception, a log line or a report.

    The API's own errors are a short JSON envelope and are kept whole. Anything
    else comes from in front of the API — Cloudflare's or Railway's error page
    — and quoting its HTML in full would put a page of markup in a Discord run
    report. An HTML page is reduced to its title and, when Cloudflare served it,
    its Ray ID (what Cloudflare support asks for); other text is cut short.
    """
    text = body.strip()
    if not text:
        return "(empty body)"
    if text[0] in "{[":
        return text
    if _is_html(text):
        found = _TITLE.search(text)
        title = " ".join(html.unescape(found.group(1)).split()) if found else ""
        ray = _RAY_ID.search(text)
        parts = [f"HTML error page: {title}" if title else "HTML error page"]
        if ray:
            parts.append(f"Cloudflare ray {ray.group(1)}")
        return ", ".join(parts)
    if len(text) > _MAX_BODY_CHARS:
        return f"{text[:_MAX_BODY_CHARS].rstrip()}… ({len(text)} chars)"
    return text


def error_for(status_code: int, body: str, path: str) -> KaianoApiError:
    """The exception for a non-2xx response: unavailable, or the API's refusal
    (:class:`OtherLibraryError` for a link across libraries).

    The message is :func:`summarize_body` of the body, never a whole HTML page.
    """
    message = summarize_body(body)
    if status_code in _UNAVAILABLE_STATUSES or is_edge_not_found(status_code, body):
        return ApiUnavailable(status_code=status_code, message=message, path=path)
    if status_code == 409 and _error_code(body) == "other_library":
        return OtherLibraryError(status_code=status_code, message=message, path=path)
    return KaianoApiError(status_code=status_code, message=message, path=path)
