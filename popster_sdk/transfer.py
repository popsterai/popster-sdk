# Generated from the shared SDK runtime. Do not edit this copy.
"""Send a large file in parts, and continue after a failure."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from .transport import (
    RETRY_STATUS,
    ApiError,
    Transport,
    error_detail,
    json_object,
    retry_after,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path
    from typing import BinaryIO

    import httpx

_MAX_PART_BYTES = 8 << 20
_SEND_BLOCK = 1 << 18
# The server adds a part in a moment. It stores the file before the last answer.
_PROBE_TIMEOUT_S = 30.0
_PART_TIMEOUT_S = 120.0
_STORE_TIMEOUT_S = 300.0
_CONFLICT = 409
# A proxy such as Cloudflare answers 520 to 524 when it cannot reach the server.
_TRY_AGAIN = RETRY_STATUS | {_CONFLICT, *range(520, 525)}
_PATIENCE_S = 300.0
_LONGEST_RETRY_S = 15.0
_SHORTEST_RETRY_S = 0.1
_MOST_DOUBLINGS = 10


def sha256_file(path: Path) -> str:
    """Return the SHA-256 hex digest of a file."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _counter(
    on_progress: Callable[[int, int], None] | None, offset: int, size: int
) -> Callable[[int], None] | None:
    """Return what reports the sent bytes of a part as those of the file."""
    if on_progress is None:
        return None

    def on_sent(sent: int) -> None:
        on_progress(offset + sent, size)

    return on_sent


@dataclass(frozen=True)
class _FilePart:
    """Read the same range on each iteration, including a retry after a 401."""

    handle: BinaryIO
    offset: int
    length: int
    on_sent: Callable[[int], None] | None

    def __iter__(self) -> Iterator[bytes]:
        self.handle.seek(self.offset)
        sent = 0
        while sent < self.length:
            block = self.handle.read(min(_SEND_BLOCK, self.length - sent))
            if not block:
                msg = "The file was truncated during upload."
                raise OSError(msg)
            yield block
            sent += len(block)
            if self.on_sent is not None:
                self.on_sent(sent)


@dataclass
class Patience:
    """Repeat failed work until it makes no progress for a time.

    The time starts at the first failure. It counts the pauses and the attempts
    between them.
    """

    seconds: float
    """The time without progress after which the work gives up."""
    backoff: Callable[[int], float]
    """Return the pause before an attempt, from 1."""
    sleep: Callable[[float], None]
    on_retry: Callable[[str, float], None] | None = None
    """Gets the reason of a failure and the seconds that are left."""
    _failures: int = 0
    _spent: float = 0.0
    _since: float = 0.0

    def progress(self) -> None:
        """Start again with the complete time."""
        self._failures = 0
        self._spent = 0.0

    def pause(self, reason: str, least_s: float = 0.0) -> bool:
        """Wait before the next attempt. Return False when the time is over."""
        if self._failures:
            self._spent += time.monotonic() - self._since
        left = self.seconds - self._spent
        if left <= 0:
            return False
        self._failures += 1
        if self.on_retry is not None:
            self.on_retry(reason, left)
        pause = min(max(self.backoff(self._failures), least_s), left)
        self.sleep(pause)
        self._spent += pause
        self._since = time.monotonic()
        return True


class UploadClient(Transport):
    """A client that sends files to an upload session of the API.

    Each part has a `Content-Range`. The answer to a part gives `received`
    until the file is complete. `bytes */TOTAL` without a body asks for it.
    """

    def _patience(
        self,
        on_retry: Callable[[str, float], None] | None = None,
        seconds: float = _PATIENCE_S,
    ) -> Patience:
        """Return how long to repeat. A client with `retries=0` does not repeat."""
        return Patience(
            seconds=seconds if self.retries > 0 else 0.0,
            backoff=self._retry_pause,
            sleep=self._sleep,
            on_retry=on_retry,
        )

    def _retry_pause(self, attempt: int) -> float:
        """Return a short pause, so that an upload goes on soon after an outage."""
        pause = self._backoff(min(attempt, _MOST_DOUBLINGS), _LONGEST_RETRY_S)
        return max(pause, _SHORTEST_RETRY_S)

    def _put_part(
        self,
        upload_path: str,
        content: bytes | _FilePart,
        length: int,
        span: str,
        timeout_s: float,
    ) -> tuple[httpx.Response | None, str, float]:
        """Send one part. Return the answer, if any.

        After a failure that can end, return also its reason and the pause that
        the server asks for.
        """
        try:
            reply = self._send(
                "PUT",
                upload_path,
                retry=False,
                content=content,
                replayable=True,
                headers={
                    "Content-Length": str(length),
                    "Content-Range": f"bytes {span}",
                    "Content-Type": "application/octet-stream",
                },
                ok_status=_TRY_AGAIN,
                timeout_s=timeout_s,
            )
        except ApiError as exc:
            if exc.status_code:
                raise
            return None, exc.detail, 0.0
        except ConnectionError as exc:
            # The sign-in could not be renewed.
            return None, str(exc), 0.0
        if reply.is_success:
            return reply, "", 0.0
        reason = f"{error_detail(reply)} ({reply.status_code})"
        return reply, reason, retry_after(reply)

    def _send_parts(
        self,
        path: Path,
        upload_path: str,
        *,
        part_bytes: int,
        on_progress: Callable[[int, int], None] | None = None,
        on_retry: Callable[[str, float], None] | None = None,
        resume: bool = False,
    ) -> dict[str, Any]:
        """Send a file to an upload session and return the stored media.

        After a failed or refused part, the client asks for the received byte
        count and continues from there. With RESUME it asks first: another
        process sent some parts.

        ON_PROGRESS gets the sent and total byte counts. The sent count goes
        back when a part is sent again. ON_RETRY gets the reason of a failure
        and the seconds that are left, before each pause.

        Raises:
            ApiError: With the status 0 after 5 minutes in which the server got
                no new part, 409 when it refuses the same part again and again,
                or at once with the status of another refusal.

        """
        size = path.stat().st_size
        patience = self._patience(on_retry)
        offset = stored = refusals = 0
        asking = resume

        with path.open("rb") as handle:
            while True:
                length = min(part_bytes, _MAX_PART_BYTES, max(0, size - offset))
                timeout_s = _PROBE_TIMEOUT_S if asking else _PART_TIMEOUT_S
                if offset + length >= size:
                    timeout_s = _STORE_TIMEOUT_S
                content: bytes | _FilePart = b""
                span = f"*/{size}"
                if not asking:
                    on_sent = _counter(on_progress, offset, size)
                    content = _FilePart(handle, offset, length, on_sent)
                    span = f"{offset}-{offset + length - 1}/{size}"
                reply, reason, least_s = self._put_part(
                    upload_path, content, 0 if asking else length, span, timeout_s
                )
                if reply is not None and reply.status_code == _CONFLICT:
                    refusals += 1
                elif reply is not None and reply.is_success:
                    data = json_object(reply.json(), product_name=self.product_name)
                    if "received" not in data:
                        return data
                    before, offset = offset, int(data["received"])
                    if offset > stored:
                        stored, refusals = offset, 0
                        patience.progress()
                    if offset < size and (asking or offset > before):
                        asking = False
                        continue
                    refusals += 1
                    reason = f"the server has {offset} of {size} bytes"
                asking = True
                refused = refusals > self.retries
                if refused or not patience.pause(reason, least_s):
                    status = _CONFLICT if refused else 0
                    detail = f"no more progress: {reason}"
                    error = self._error("PUT", upload_path, status, detail)
                    raise error
