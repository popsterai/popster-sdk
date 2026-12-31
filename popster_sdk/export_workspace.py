"""The command `popster export`: turn the workspace export into files."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from popster_sdk._base import PopsterError
from popster_sdk.transport import as_json
from popster_sdk.workspace_export import (
    ExportMediaItem,
    WorkspaceExportPlan,
    run_workspace_export,
    safe_filename,
)

if TYPE_CHECKING:
    import argparse

    from popster_sdk.client import PopsterClient
    from popster_sdk.models import WorkspaceExport

_PICTURES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
# The data files, each with the parts of the export that it has.
_GROUPS = {
    "workspace": ("schema_version", "exported_at", "workspace"),
    "members": ("members", "invitations"),
    "library": ("tags", "templates", "saved_replies"),
}
_PARTS = ("channels", "publications", "inbox", "analytics", "webhooks", "media")


def _read(client: PopsterClient) -> WorkspaceExport:
    try:
        return client.export_workspace()
    except PopsterError as exc:
        if exc.status_code != 403:
            raise
        msg = (
            "Only an admin of the workspace can export it. Run `popster login` as an "
            "admin, or set POPSTER_API_TOKEN to a token with the role admin. "
            "`popster whoami` shows your role."
        )
        raise ValueError(msg) from exc


def _files(export: WorkspaceExport) -> list[ExportMediaItem]:
    """Return the files to download. An ID in each name keeps the names apart."""
    items = [
        ExportMediaItem(
            id=media.id,
            path=f"media/{media.id}-{safe_filename(media.filename)}",
            download_path=media.download_path,
            sha256=media.sha256,
            size_bytes=media.size_bytes,
            content_type=media.content_type,
            optional=media.optional,
        )
        for media in export.media
        if media.download_path is not None
    ]
    avatar = export.workspace.avatar
    if avatar is not None:
        suffix = _PICTURES.get(avatar.content_type, "")
        items.append(
            ExportMediaItem(
                id="workspace-avatar",
                path=f"workspace/avatar{suffix}",
                download_path=avatar.download_path,
                sha256=avatar.sha256,
                content_type=avatar.content_type,
                optional=True,
            )
        )
    return items


def plan(export: WorkspaceExport) -> WorkspaceExportPlan:
    """Return the files of an export: the JSON data in `data/`, then the media."""
    data: dict[str, Any] = as_json(export)
    files = {
        f"data/{name}.json": {part: data[part] for part in parts}
        for name, parts in _GROUPS.items()
    } | {f"data/{part}.json": data[part] for part in _PARTS}
    return WorkspaceExportPlan(
        workspace_id=export.workspace.id,
        workspace_name=export.workspace.name,
        exported_at=data["exported_at"],
        files=files,
        media=_files(export),
        excluded=export.excluded,
        notes=export.notes,
    )


def export_workspace(
    args: argparse.Namespace, client: PopsterClient
) -> tuple[dict[str, Any], int]:
    """Write the export of the workspace. Return its summary and the exit code."""
    return run_workspace_export(
        client,
        plan(_read(client)),
        args.folder,
        include_media=not args.no_media,
        concurrency=args.concurrency,
        quiet=args.quiet,
    )
