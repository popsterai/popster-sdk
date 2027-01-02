"""Remember the unfinished uploads, so that the same command can continue one.

The server keeps the parts of an upload for one hour after the last one. The
upload URL is a credential: its file is in the private folder of the sign-in,
only the user can read it, and it goes away with the upload.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import time
from typing import TYPE_CHECKING

from popster_sdk import auth
from popster_sdk.models import UploadRequest, UploadTicket

if TYPE_CHECKING:
    from pathlib import Path

# The server accepts no part later than this after the start.
_LONGEST_S = 6 * 3600


def record(origin: str, scope: list[str], path: Path, request: UploadRequest) -> Path:
    """Return the place of the record of an upload.

    Another workspace or user, a changed file and another name or type are
    another upload. The server prepares a video before it stores it, so its
    SHA-256 cannot show later that the file changed.
    """
    stat = path.stat()
    file = (str(path.resolve()), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    key = json.dumps([origin, *scope, *file, request.model_dump(mode="json")])
    name = hashlib.sha256(key.encode()).hexdigest()[:32]
    return auth.config_dir() / "uploads" / f"{name}.json"


def load(place: Path) -> UploadTicket | None:
    """Return the upload that the record names, or None."""
    try:
        if time.time() - place.stat().st_mtime > _LONGEST_S:
            return None
        return UploadTicket.model_validate_json(place.read_bytes())
    except (OSError, ValueError):
        return None


def save(place: Path, ticket: UploadTicket) -> None:
    """Write the record, and delete those that are too old to continue.

    Without a record the upload works, and only a second run cannot continue.
    """
    with contextlib.suppress(OSError):
        auth.write_private(place, ticket.model_dump(mode="json"))
        for old in place.parent.iterdir():
            if time.time() - old.stat().st_mtime > _LONGEST_S:
                old.unlink(missing_ok=True)


def forget(place: Path) -> None:
    """Delete the record of a finished or refused upload."""
    with contextlib.suppress(OSError):
        place.unlink(missing_ok=True)
