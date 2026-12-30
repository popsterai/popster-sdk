# Generated from opendle-lib, src/opendle/sdk/runtime. Do not edit this copy.
"""Send a large file in parts, and continue after a failure."""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING, Any

from .transport import RETRY_STATUS, ApiError, Transport, error_detail, json_object

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    import httpx

_BLOCK = 1 << 20
_SEND_BLOCK = 1 << 18
_PART_TIMEOUT_S = 300.0
_CONFLICT = 409


def sha256_file(path: Path) -> str:
    """Return the SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(_BLOCK):
            digest.update(block)
    return digest.hexdigest()


def _counter(
    on_progress: Callable[[int, int], None] | None, offset: int, size: int
) -> Callable[[int], None] | None:
    """Return what reports the sent bytes of a part as those of the file."""
    if on_progress is None:
        return None

    def on_sent(sent: int) -> None:
        on_progress(offset + sent, size)

    return on_sent


class UploadClient(Transport):
    """A client that sends files to an upload session of the API.

    Each part has a `Content-Range`. The answer to a part gives `received`
    until the file is complete. `bytes */TOTAL` without a body asks for it.
    """

    def _put_part(
        self,
        upload_path: str,
        content: bytes,
        span: str,
        on_sent: Callable[[int], None] | None = None,
    ) -> httpx.Response | None:
        """Send one part. Return None after a failure that a retry can fix."""

        def blocks(report: Callable[[int], None]) -> Iterator[bytes]:
            for start in range(0, len(content), _SEND_BLOCK):
                block = content[start : start + _SEND_BLOCK]
                yield block
                report(start + len(block))

        try:
            return self._send(
                "PUT",
                upload_path,
                retry=False,
                content=blocks(on_sent) if on_sent else content,
                headers={
                    "Content-Length": str(len(content)),
                    "Content-Range": f"bytes {span}",
                    "Content-Type": "application/octet-stream",
                },
                ok_status=frozenset({_CONFLICT}),
                timeout_s=_PART_TIMEOUT_S,
            )
        except ApiError as exc:
            if exc.status_code in {0, *RETRY_STATUS}:
                return None
            raise

    def _send_parts(
        self,
        path: Path,
        upload_path: str,
        *,
        part_bytes: int,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, Any]:
        """Send a file to an upload session and return the stored media.

        After a failed or refused part, the client asks for the received byte
        count and continues from there. ON_PROGRESS gets the sent and total
        byte counts. The sent count goes back when a part is sent again.
        """
        size = path.stat().st_size
        offset = 0
        failures = 0

        with path.open("rb") as handle:
            while True:
                handle.seek(offset)
                chunk = handle.read(part_bytes)
                reply = self._put_part(
                    upload_path,
                    chunk,
                    f"{offset}-{offset + len(chunk) - 1}/{size}",
                    _counter(on_progress, offset, size),
                )
                if reply is None or reply.status_code == _CONFLICT:
                    if failures >= self.retries:
                        detail = (
                            error_detail(reply) if reply is not None else "no answer"
                        )
                        raise self._error("PUT", upload_path, 0, detail)
                    failures += 1
                    self._sleep(self.backoff_s * 2**failures)
                    reply = self._put_part(upload_path, b"", f"*/{size}")
                    if reply is None or reply.status_code == _CONFLICT:
                        continue
                else:
                    failures = 0
                data = json_object(reply.json())
                if "received" not in data:
                    return data
                offset = int(data["received"])
