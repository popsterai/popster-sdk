"""Popster.ai API client: the generated route methods and the file upload."""

from __future__ import annotations

from mimetypes import guess_type
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from popster_sdk import uploads
from popster_sdk._base import PopsterError
from popster_sdk._operations import Operations
from popster_sdk.models import MediaView, UploadRequest, UploadTicket
from popster_sdk.transport import as_json, json_object

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


_FILE_LIMIT = 2 * 1024**3
# It is not worth a record to continue a smaller file.
_RESUME_FROM = 16 << 20
# After the last part, the server can need this time to store a large file.
_STORE_S = 300.0
_LOOKUP_S = 10.0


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
        on_retry: Callable[[str, float], None] | None = None,
        resume: bool = False,
    ) -> MediaView:
        """Upload a picture or a video of up to 2 GiB and return the stored media.

        A large file goes in parts, and a failed part continues where it
        stopped. The upload gives up after 5 minutes without progress. NAME
        overrides the filename of PATH (and is used to guess CONTENT_TYPE when
        omitted). DURATION is the media length in seconds when known.

        ON_PROGRESS gets the sent and the total byte count. ON_RETRY gets the
        reason of each failure and the seconds that are left. With RESUME, an
        upload of a large file that stopped continues in the next call, also
        in another process: its upload URL stays in the folder of the sign-in.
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
        place = None
        if resume and size >= _RESUME_FROM:
            place = uploads.record(self.api_url, self.report_scope(), path, request)
            if ticket := uploads.load(place):
                try:
                    return self._transfer(
                        path, ticket, place, on_progress, on_retry, resume=True
                    )
                except PopsterError as error:
                    # The server cannot continue this upload: send the file again.
                    if error.status_code not in {404, 409, 410}:
                        raise
        ticket = self.create_media_upload(request)
        if size > ticket.max_bytes:
            msg = f"{path} has {size} bytes. The limit is {ticket.max_bytes}."
            raise ValueError(msg)
        if place is not None:
            uploads.save(place, ticket)
        return self._transfer(path, ticket, place, on_progress, on_retry)

    def _transfer(
        self,
        path: Path,
        ticket: UploadTicket,
        place: Path | None,
        on_progress: Callable[[int, int], None] | None,
        on_retry: Callable[[str, float], None] | None,
        *,
        resume: bool = False,
    ) -> MediaView:
        """Send the file to its upload URL. Keep PLACE when a run can continue."""
        size = path.stat().st_size
        sent = 0

        def count(done: int, total: int) -> None:
            nonlocal sent
            sent = done
            if on_progress is not None:
                on_progress(done, total)

        # Only the path: the file never goes to another host.
        try:
            stored = MediaView.model_validate(
                self._send_parts(
                    path,
                    urlsplit(ticket.upload_url).path,
                    part_bytes=ticket.part_bytes,
                    on_progress=count,
                    on_retry=on_retry,
                    resume=resume,
                )
            )
        except PopsterError as error:
            # The final PUT consumes the ticket before the file finishes storing.
            # A progress probe can get 404 even when the upload succeeded.
            found = None
            if ticket.media_id and (sent == size or resume):
                seconds = _LOOKUP_S
                if sent == size and error.status_code == 404:
                    seconds = _STORE_S
                found = self._find_stored(
                    ticket.media_id, error.status_code, seconds, on_retry
                )
            if found is None:
                detail = error.detail
                if place is not None:
                    if error.status_code:
                        uploads.forget(place)
                    else:
                        again = "Upload the same file again within an hour to continue."
                        detail = f"{detail.rstrip('.')}. {again}"
                # The upload URL is a credential. Keep it out of error messages.
                raise PopsterError(
                    "PUT",
                    "/api/v1/media/uploads",
                    error.status_code,
                    detail,
                    problems=error.problems,
                ) from None
            stored = found
        if place is not None:
            uploads.forget(place)
        return stored

    def _find_stored(
        self,
        media_id: str,
        status_code: int,
        seconds: float,
        on_retry: Callable[[str, float], None] | None,
    ) -> MediaView | None:
        """Look for the file of an upload whose last answer was lost."""
        if status_code not in {0, 404, 500}:
            return None
        patience = self._patience(on_retry, seconds)
        while True:
            try:
                return self.read_media(media_id)
            except PopsterError as error:
                if error.status_code not in {0, 404}:
                    return None
            if not patience.pause("the server is storing the file"):
                return None
