# Generated from the shared SDK runtime. Do not edit this copy.
"""Write the data and the media of a workspace to a folder.

The SDK reads the data of its product and makes a `WorkspaceExportPlan`. This
module writes the files. A second run in the same folder continues: it keeps
each media file that is already there.
"""

from __future__ import annotations

import json
import re
import shlex
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .product import PRODUCT

if TYPE_CHECKING:
    import argparse
    from collections.abc import Callable, Generator, Mapping, Sequence
    from typing import TextIO

    from .transport import Transport

_README = "README.txt"
_MANIFEST = "manifest.json"
_MOST_DOWNLOADS = 16
_GONE = frozenset({404, 410})
_LONGEST_NAME = 180
_SUFFIX = re.compile(r"\.[A-Za-z0-9]{1,16}$")
_FORBIDDEN = frozenset('<>:"/\\|?*')
# Windows opens a device for these names, with any suffix.
_DEVICE = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d)(?:\.|$)", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ExportMediaItem:
    """One file to download. An `optional` file can be gone on the server."""

    id: str
    path: str
    """The place in the export folder, relative, with `/`."""
    download_path: str
    """The API path of the content, from `/api/v1/`."""
    sha256: str | None = None
    size_bytes: int | None = None
    content_type: str | None = None
    optional: bool = False


@dataclass(frozen=True, slots=True)
class WorkspaceExportPlan:
    """All that an export contains. `files` has the JSON data for each path."""

    workspace_id: str
    workspace_name: str
    exported_at: str
    """The time of the export in ISO 8601."""
    files: Mapping[str, Any]
    media: Sequence[ExportMediaItem]
    excluded: Sequence[str] = ()
    """What the export leaves out, for the reader."""
    notes: Sequence[str] = ()


@dataclass(slots=True)
class _Result:
    """What happened to one media file."""

    status: str
    sha256: str | None = None
    size_bytes: int | None = None
    error: str | None = None


def safe_filename(name: str, fallback: str = "file") -> str:
    """Return NAME as one file name that each operating system accepts.

    Return FALLBACK when no part of NAME is usable. Two names can give the same
    result: add an ID where names can repeat.
    """
    text = "".join(
        char if char.isprintable() and char not in _FORBIDDEN else "-"
        for char in unicodedata.normalize("NFC", name)
    ).strip(" .")
    found = _SUFFIX.search(text)
    suffix = found[0] if found else ""
    stem = text.removesuffix(suffix).encode()[: _LONGEST_NAME - len(suffix)]
    text = (stem.decode(errors="ignore").rstrip(" .") + suffix).strip(" .")
    if not text.strip("-"):
        return fallback
    return f"_{text}" if _DEVICE.match(text) else text


def default_export_dir(
    workspace_name: str, workspace_id: str, exported_at: str
) -> Path:
    """Return the folder of an export: the product, the workspace and the day.

    Raises:
        ValueError: When EXPORTED_AT is not a time in ISO 8601.

    """
    day = datetime.fromisoformat(exported_at).date()
    for value in (workspace_name, workspace_id):
        ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore")
        slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.decode().lower())[:60].strip("-")
        if slug:
            break
    else:
        slug = "workspace"
    return Path(f"{PRODUCT.command}-export-{slug}-{day.isoformat()}")


def add_export_parser(sub: Any) -> argparse.ArgumentParser:
    """Add the command `export`. The SDK makes the plan and runs the export."""
    p: argparse.ArgumentParser = sub.add_parser(
        "export", help="Download the data and the media of the workspace to a folder."
    )
    p.add_argument(
        "folder",
        type=Path,
        nargs="?",
        default=None,
        help="Output folder. Default: a dated workspace folder in the current "
        "directory. Use the folder of an earlier export to continue it.",
    )
    p.add_argument(
        "--no-media",
        action="store_true",
        help="Write only the JSON data and do not download media files.",
    )
    p.add_argument(
        "--concurrency",
        type=int,
        default=4,
        help=f"Parallel media downloads, 1-{_MOST_DOWNLOADS} (default: 4).",
    )
    p.add_argument(
        "--quiet", action="store_true", help="Hide the progress lines on stderr."
    )
    return p


@contextmanager
def _replacing(path: Path) -> Generator[TextIO]:
    """Replace a file at once, so that no reader gets a part of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.part")
    try:
        with part.open("w", encoding="utf-8", newline="\n") as file:
            yield file
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)


def _json_value(value: object) -> Any:
    """Return a response model as data, and another unknown value as text."""
    from .transport import as_json

    data = as_json(value)
    return str(value) if data is value else data


def write_json_atomic(path: Path, data: Any) -> None:
    """Replace a JSON file at once. DATA can contain response models."""
    with _replacing(path) as file:
        # In blocks: the text of a large workspace has hundreds of megabytes.
        json.dump(data, file, indent=2, ensure_ascii=False, default=_json_value)
        file.write("\n")


def _inside(root: Path, path: str) -> Path:
    """Return a place in the export folder. A link must not lead out of it."""
    unsafe = "\\" in path or not path.isprintable()
    target = root / path
    if (
        unsafe
        or any(part in {"", ".", ".."} for part in path.split("/"))
        or not target.resolve().is_relative_to(root.resolve())
    ):
        msg = f"The export has a path outside its folder: {path!r}."
        raise ValueError(msg)
    if path.casefold() in {_README.casefold(), _MANIFEST}:
        msg = f"The export writes {path} itself."
        raise ValueError(msg)
    return target


def _unique(media: Sequence[ExportMediaItem]) -> list[ExportMediaItem]:
    """Keep one item for each path. Refuse two different files at one path."""
    found: dict[str, ExportMediaItem] = {}
    for item in media:
        first = found.setdefault(item.path, item)
        if first.id != item.id and (
            first.sha256 is None or first.sha256 != item.sha256
        ):
            msg = f"The media {first.id} and {item.id} have the same path {item.path}."
            raise ValueError(msg)
    return list(found.values())


def _check_folder(root: Path, workspace_id: str) -> None:
    """Refuse a folder that would lose files of the user or of another export."""
    if (root / _MANIFEST).exists():
        from .auth import read_json

        manifest = read_json(root / _MANIFEST)
        known = (manifest.get("product"), manifest.get("workspace_id"))
        if known == (PRODUCT.name, workspace_id):
            return
    elif not root.exists() or (root.is_dir() and not any(root.iterdir())):
        return
    msg = f"{root} has other files. Choose an empty folder for this export."
    raise ValueError(msg)


def _is_complete(target: Path, item: ExportMediaItem) -> bool:
    """Tell whether an earlier run already downloaded the file."""
    if not target.is_file():
        return False
    if item.sha256 is not None:
        from .transfer import sha256_file

        return sha256_file(target) == item.sha256.lower()
    return item.size_bytes is not None and target.stat().st_size == item.size_bytes


def _download(transport: Transport, target: Path, item: ExportMediaItem) -> _Result:
    """Download one file. A problem of one file does not stop the others."""
    import httpx

    from .transport import ApiError

    try:
        if _is_complete(target, item):
            return _Result("skipped", item.sha256, target.stat().st_size)
        size, sha256 = transport.download_file(
            item.download_path, target, expected_sha256=item.sha256
        )
    except ApiError as exc:
        gone = item.optional and exc.status_code in _GONE
        return _Result("missing" if gone else "failed", error=str(exc))
    except (OSError, ValueError, httpx.HTTPError) as exc:
        return _Result("failed", error=str(exc))
    return _Result("downloaded", sha256, size)


def _download_all(
    transport: Transport,
    root: Path,
    media: Sequence[ExportMediaItem],
    results: list[_Result],
    *,
    concurrency: int,
    say: Callable[[str], None],
) -> None:
    """Download the files in parallel and keep each result at its position."""
    pool = ThreadPoolExecutor(max_workers=concurrency)
    try:
        waiting = {
            pool.submit(_download, transport, root / item.path, item): index
            for index, item in enumerate(media)
        }
        for count, future in enumerate(as_completed(waiting), start=1):
            index = waiting[future]
            result = results[index] = future.result()
            reason = f": {result.error}" if result.error else ""
            say(f"[{count}/{len(media)}] {result.status} {media[index].path}{reason}")
    finally:
        # Ctrl-C waits for the running downloads and starts no other.
        pool.shutdown(cancel_futures=True)


def _warnings(
    media: Sequence[ExportMediaItem], results: Sequence[_Result]
) -> list[str]:
    """Return what the reader must know about the files of a complete export."""
    found: list[str] = []
    for item, result in zip(media, results, strict=True):
        if result.status == "missing":
            found.append(f"{item.path} is no longer on the server.")
        elif (
            result.status == "downloaded"
            and item.size_bytes is not None
            and item.size_bytes != result.size_bytes
        ):
            found.append(
                f"{item.path} has {result.size_bytes} bytes, "
                f"expected {item.size_bytes}."
            )
    return found


def _media_entry(item: ExportMediaItem, result: _Result) -> dict[str, Any]:
    size = item.size_bytes if result.size_bytes is None else result.size_bytes
    return {
        "id": item.id,
        "path": item.path,
        "status": result.status,
        "content_type": item.content_type,
        "size_bytes": size,
        "sha256": result.sha256 or item.sha256,
        "error": result.error,
    }


def _readme(plan: WorkspaceExportPlan, manifest: Mapping[str, Any], root: Path) -> str:
    """Return the text for a person who opens the folder."""
    lines = [
        f"{PRODUCT.name} export of the workspace {plan.workspace_name}",
        f"Date: {plan.exported_at}",
        "",
        f"{_MANIFEST} lists each file, its state and its SHA-256.",
        f"JSON files with the data: {len(manifest['data_files'])}",
        f"Media files: {manifest['media_summary']['total']}",
    ]
    if not manifest["include_media"]:
        lines.append("The media files were not requested.")
    if not manifest["complete"]:
        lines += [
            "",
            "Some media files are missing. To download them, run:",
            f"{PRODUCT.command} export {shlex.quote(str(root))}",
        ]
    for title, values in (
        ("Not in this export:", plan.excluded),
        ("Notes:", plan.notes),
        ("Warnings:", manifest["warnings"]),
    ):
        if values:
            lines += ["", title, *(f"- {value}" for value in values)]
    return "\n".join(lines) + "\n"


def run_workspace_export(
    transport: Transport,
    plan: WorkspaceExportPlan,
    destination: Path | None = None,
    *,
    include_media: bool = True,
    concurrency: int = 4,
    quiet: bool = False,
) -> tuple[dict[str, Any], int]:
    """Write the export. Return its summary and the exit code of the command.

    The code is 1 when a file failed that is not optional: the other files are
    there, and the same command continues. A complete export gives 0, also
    without media. `manifest.json` says `complete: false` until the end.

    A media file is `downloaded`, `skipped` (already there), `missing` (an
    optional file that the server does not have), `failed`, `pending` or
    `not_requested`.

    Raises:
        ValueError: When a path is not permitted, two files have the same path,
            CONCURRENCY is not from 1 to 16, or the folder has other files.

    """
    if not 1 <= concurrency <= _MOST_DOWNLOADS:
        msg = f"Use from 1 to {_MOST_DOWNLOADS} parallel downloads."
        raise ValueError(msg)
    root = (
        default_export_dir(plan.workspace_name, plan.workspace_id, plan.exported_at)
        if destination is None
        else destination
    )
    media = _unique(plan.media)
    data_files = {_inside(root, path): data for path, data in plan.files.items()}
    for item in media:
        if _inside(root, item.path) in data_files:
            msg = f"The export has two files at {item.path}."
            raise ValueError(msg)
    _check_folder(root, plan.workspace_id)

    def say(text: str) -> None:
        if not quiet:
            print(text, file=sys.stderr, flush=True)

    results = [_Result("pending" if include_media else "not_requested") for _ in media]

    def manifest(*, complete: bool) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "product": PRODUCT.name,
            "api_url": transport.api_url,
            "workspace_id": plan.workspace_id,
            "workspace_name": plan.workspace_name,
            "exported_at": plan.exported_at,
            "include_media": include_media,
            "complete": complete,
            "data_files": sorted(plan.files),
            "media_summary": {
                "total": len(media),
                **Counter(result.status for result in results),
            },
            "media": [
                _media_entry(item, result)
                for item, result in zip(media, results, strict=True)
            ],
            "excluded": list(plan.excluded),
            "notes": list(plan.notes),
            "warnings": _warnings(media, results),
        }

    # An export that stops early must not look complete, and can continue.
    write_json_atomic(root / _MANIFEST, manifest(complete=False))
    say(f"Writing {len(data_files)} data files to {root}")
    for target, data in data_files.items():
        write_json_atomic(target, data)
    if include_media:
        _download_all(transport, root, media, results, concurrency=concurrency, say=say)
    complete = all(result.status != "failed" for result in results)
    final = manifest(complete=complete)
    with _replacing(root / _README) as file:
        file.write(_readme(plan, final, root))
    write_json_atomic(root / _MANIFEST, final)
    entries: list[dict[str, Any]] = final.pop("media")
    summary = {
        "folder": str(root.resolve()),
        **final,
        "failed": [
            {"path": entry["path"], "error": entry["error"]}
            for entry in entries
            if entry["status"] == "failed"
        ],
    }
    return summary, 0 if complete else 1
