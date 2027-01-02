"""Popster.ai API client: the generated route methods and the file upload."""

from __future__ import annotations

from mimetypes import guess_type
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from popster_sdk._base import PopsterError
from popster_sdk._operations import Operations
from popster_sdk.models import MediaView, UploadRequest
from popster_sdk.transport import as_json, json_object

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


_FILE_LIMIT = 2 * 1024**3


class PopsterClient(Operations):
    """Typed access to one workspace of Popster.ai."""

    def whoami(self) -> dict[str, Any]:
        """Return the user, the workspace, the role and the publish mode."""
        return json_object(as_json(self.read_access()))

    def report_scope(self) -> list[str]:
        """Return the workspace and the user that a report preview belongs to."""
        access = self.read_access()
        return [access.workspace.id, access.user_id]

    def upload_media(
        self,
        path: Path,
        *,
        name: str | None = None,
        content_type: str | None = None,
        duration: float | None = None,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> MediaView:
        """Upload a picture or a video of up to 2 GiB and return the stored media.

        A large file goes in parts, and a failed part continues where it
        stopped. NAME overrides the filename of PATH (and is used to guess
        CONTENT_TYPE when omitted). DURATION is the media length in seconds
        when known. ON_PROGRESS gets the sent and the total byte count.
        """
        size = path.stat().st_size
        if size == 0:
            msg = f"{path} is empty."
            raise ValueError(msg)
        if size > _FILE_LIMIT:
            msg = f"{path} has {size} bytes. The limit is {_FILE_LIMIT}."
            raise ValueError(msg)
        upload_name = path.name if name is None else name
        resolved_content_type = content_type or guess_type(upload_name)[0]
        request = (
            UploadRequest(name=upload_name, content_type=resolved_content_type)
            if duration is None
            else UploadRequest(
                name=upload_name,
                content_type=resolved_content_type,
                duration=duration,
            )
        )
        ticket = self.create_media_upload(request)
        if size > ticket.max_bytes:
            msg = f"{path} has {size} bytes. The limit is {ticket.max_bytes}."
            raise ValueError(msg)
        # Only the path: the file never goes to another host.
        try:
            stored = self._send_parts(
                path,
                urlsplit(ticket.upload_url).path,
                part_bytes=ticket.part_bytes,
                on_progress=on_progress,
            )
        except PopsterError as error:
            # The final PUT consumes the ticket before the file finishes storing.
            # A progress probe can get 404 even when the upload succeeded.
            if ticket.media_id and error.status_code in {0, 404, 500}:
                for attempt in range(self.retries + 1):
                    if attempt:
                        self._sleep(self.backoff_s * 2 ** (attempt - 1))
                    try:
                        return self.read_media(ticket.media_id)
                    except PopsterError as lookup:
                        if lookup.status_code != 404:
                            raise
            # The upload URL is a credential. Keep it out of error messages.
            raise PopsterError(
                "PUT",
                "/api/v1/media/uploads",
                error.status_code,
                error.detail,
                problems=error.problems,
            ) from None
        return MediaView.model_validate(stored)
