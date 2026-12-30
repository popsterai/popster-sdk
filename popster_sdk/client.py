"""Popster.ai API client: the generated route methods and the file upload."""

from __future__ import annotations

from mimetypes import guess_type
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from popster_sdk._operations import Operations
from popster_sdk.models import MediaView, UploadRequest
from popster_sdk.transport import as_json, json_object

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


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
        content_type: str | None = None,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> MediaView:
        """Upload a picture or a video of up to 2 GiB and return the stored media.

        A large file goes in parts, and a failed part continues where it
        stopped. ON_PROGRESS gets the sent and the total byte count.
        """
        size = path.stat().st_size
        if size == 0:
            msg = f"{path} is empty."
            raise ValueError(msg)
        ticket = self.create_media_upload(
            UploadRequest(
                name=path.name, content_type=content_type or guess_type(path.name)[0]
            )
        )
        if size > ticket.max_bytes:
            msg = f"{path} has {size} bytes. The limit is {ticket.max_bytes}."
            raise ValueError(msg)
        # Only the path: the file never goes to another host.
        stored = self._send_parts(
            path,
            urlsplit(ticket.upload_url).path,
            part_bytes=ticket.part_bytes,
            on_progress=on_progress,
        )
        return MediaView.model_validate(stored)
