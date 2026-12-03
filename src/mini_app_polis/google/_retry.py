from __future__ import annotations

import random
import socket
import ssl
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

import httplib2
from googleapiclient.errors import HttpError

from mini_app_polis import logger as logger_mod
from mini_app_polis.deadline import (
    RunDeadlineReached,
    _ensure_time_left,
    _wait_crosses_deadline,
)

log = logger_mod.get_logger()

T = TypeVar("T")

#: OpenSSL 3's reason for a TLS peer that closed without close_notify.
_UNEXPECTED_EOF = "UNEXPECTED_EOF_WHILE_READING"


@dataclass(frozen=True)
class RetryConfig:
    """Retry/backoff settings for Google API calls.

    Notes:
    - `max_retries` is the canonical field.
    - `max_attempts` is accepted as a backward/ergonomic alias and mapped to `max_retries`.
    """

    max_retries: int = 8
    base_delay_s: float = 1.0
    max_delay_s: float = 60.0

    # Optional alias for ergonomics / backwards compatibility
    max_attempts: int | None = None

    def __post_init__(self) -> None:
        # Backward/ergonomic alias: allow callers to pass max_attempts.
        if self.max_attempts is not None:
            object.__setattr__(self, "max_retries", int(self.max_attempts))

        # Defensive clamping: keep config sane and avoid surprising behavior.
        # (We clamp instead of raising to keep retry helpers low-friction.)
        if self.max_retries < 1:
            object.__setattr__(self, "max_retries", 1)

        if self.base_delay_s <= 0:
            object.__setattr__(self, "base_delay_s", 0.1)

        if self.max_delay_s <= 0:
            object.__setattr__(self, "max_delay_s", 0.1)

        # Ensure max_delay_s is not smaller than base_delay_s.
        if self.max_delay_s < self.base_delay_s:
            object.__setattr__(self, "max_delay_s", float(self.base_delay_s))


def _http_status(error: HttpError) -> int | None:
    return getattr(getattr(error, "resp", None), "status", None)


def is_retryable_http_error(error: HttpError) -> bool:
    """Return True when the error is likely transient.

    We intentionally keep this conservative: retry only on transient/server
    issues and rate/quota signals.
    """

    status = _http_status(error)
    msg = str(error).lower()

    # Transient server errors
    if isinstance(status, int) and 500 <= status <= 599:
        return True

    # Too many requests
    if status == 429:
        return True

    # Timeouts
    if status == 408:
        return True

    # Some quota / rate-limit errors come back as 403 with message hints
    return status == 403 and any(
        s in msg
        for s in [
            "quota",
            "rate limit",
            "ratelimit",
            "user-rate",
            "backenderror",
        ]
    )


def is_retryable_non_http_error(error: Exception) -> bool:
    """Return True when a non-HTTP exception is likely transient.

    This covers common network/transport failures (timeouts, connection resets)
    that can happen in CI or on flaky networks.
    """

    # The run's own deadline is a TimeoutError, but retrying cannot help.
    if isinstance(error, RunDeadlineReached):
        return False

    # Common timeout signals
    if isinstance(error, (TimeoutError, socket.timeout)):
        return True

    # httplib2 transport layer errors (often wraps transient socket failures)
    if isinstance(error, httplib2.HttpLib2Error):
        return True

    # A pooled connection the peer has dropped: BrokenPipeError (EPIPE) when
    # writing to it after an idle spell, ConnectionResetError /
    # ConnectionAbortedError otherwise. httplib2 leaves the dead connection in
    # its pool, but the next attempt finds it unusable and reconnects.
    if isinstance(error, ConnectionError):
        return True

    # A TLS session the peer dropped mid-request: SSLEOFError ("EOF occurred
    # in violation of protocol") when it closes without close_notify,
    # SSLZeroReturnError when it closes cleanly. Neither is a ConnectionError
    # and SSLEOFError's errno is 8, so the checks around this would miss them.
    # The connection is gone, not the request wrong; the next attempt opens a
    # new one.
    if isinstance(error, (ssl.SSLEOFError, ssl.SSLZeroReturnError)):
        return True

    # The same dropped session under OpenSSL 3: a plain SSLError whose reason
    # is UNEXPECTED_EOF_WHILE_READING ("[SSL: UNEXPECTED_EOF_WHILE_READING]
    # unexpected eof while reading"), not an SSLEOFError. Matched on that
    # reason alone, so certificate and handshake failures stay final.
    if isinstance(error, ssl.SSLError) and _UNEXPECTED_EOF in (
        f"{getattr(error, 'reason', None) or ''} {error}"
    ):
        return True

    # Some transient connection resets/aborts surface as generic OSError
    # (keep conservative by checking errno when available).
    if isinstance(error, OSError):
        err_no = getattr(error, "errno", None)
        if err_no in {
            104,  # ECONNRESET
            110,  # ETIMEDOUT
            111,  # ECONNREFUSED (can be transient in some environments)
            113,  # EHOSTUNREACH
        }:
            return True

    return False


def _sleep_with_backoff(
    *, delay_s: float, max_delay_s: float, attempt: int, context: str
) -> bool:
    """Sleep for the next backoff and return True, or return False unslept.

    Returns False when a run deadline is set and the backoff would end at
    or past it: the caller then stops retrying and re-raises.
    """
    # exponential backoff with jitter (0.7x–1.3x)
    wait = min(max_delay_s, delay_s) * (0.7 + random.random() * 0.6)
    if _wait_crosses_deadline(wait):
        # A warning, not an error: the error that prompted the backoff is
        # re-raised to the caller, which decides whether it is one. Logged
        # at error here, error tracking filed every cut-short retry as an
        # issue of its own beside the caller's.
        log.warning(
            f"⚠️ Run deadline cuts Google API retries short while {context}: "
            f"next backoff {wait:.1f}s would pass it (attempt {attempt})"
        )
        return False
    log.warning(
        f"⚠️ Retryable Google API error while {context}; retrying in {wait:.1f}s "
        f"(attempt {attempt})"
    )
    time.sleep(wait)
    return True


def execute_with_retry(
    fn: Callable[[], T],
    *,
    context: str,
    retry: RetryConfig | None = None,
    expected_error: Callable[[HttpError], bool] | None = None,
) -> T:
    """Execute a Google API call with consistent retry/backoff.

    ``expected_error`` marks non-retryable HttpErrors the caller handles
    itself (a recipient Drive refuses, say): those are re-raised without the
    error-level log, which error tracking reports as a failure.

    Inside :func:`mini_app_polis.deadline.run_deadline`, an attempt is not
    started once the deadline has passed (raises
    :class:`~mini_app_polis.deadline.RunDeadlineReached`, chained from the
    previous error), and a backoff that would end past it is skipped: the
    error that prompted it is re-raised instead.
    """

    retry = retry or RetryConfig()
    delay = retry.base_delay_s
    last_error: Exception | None = None

    # An exception kept in a local after its except block ends closes a
    # cycle: exception -> traceback -> this frame -> last_error -> the
    # exception. The traceback's frames keep every caller's frame alive,
    # with all their locals (a file's bytes, say), until a full garbage
    # collection, which may not come before memory runs out. Clearing it
    # on the way out lets reference counting free them at once.
    try:
        for attempt in range(1, retry.max_retries + 1):
            _ensure_time_left(context, last_error)
            try:
                return fn()

            except HttpError as e:
                last_error = e
                if (not is_retryable_http_error(e)) or attempt == retry.max_retries:
                    if expected_error is not None and expected_error(e):
                        raise
                    log.error(
                        f"❌ Google API HttpError while {context} "
                        f"(attempt {attempt}/{retry.max_retries}): {e}"
                    )
                    raise

                if not _sleep_with_backoff(
                    delay_s=delay,
                    max_delay_s=retry.max_delay_s,
                    attempt=attempt,
                    context=context,
                ):
                    raise
                delay *= 2

            except Exception as e:
                # Non-HTTP exceptions: retry only when likely transient (timeouts, transport errors).
                last_error = e

                if (not is_retryable_non_http_error(e)) or attempt == retry.max_retries:
                    log.error(
                        f"❌ Non-HTTP error while {context} "
                        f"(attempt {attempt}/{retry.max_retries}): {e}"
                    )
                    raise

                if not _sleep_with_backoff(
                    delay_s=delay,
                    max_delay_s=retry.max_delay_s,
                    attempt=attempt,
                    context=context,
                ):
                    raise
                delay *= 2

        # Defensive: should be unreachable
        if last_error:
            raise last_error
        raise RuntimeError(f"Unknown error while {context}")
    finally:
        last_error = None
