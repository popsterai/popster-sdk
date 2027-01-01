"""The `popster` command of Popster.ai."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from popster_sdk import console, workspace_export
from popster_sdk.client import PopsterClient
from popster_sdk.console import emit
from popster_sdk.export_workspace import export_workspace
from popster_sdk.models import MediaReference, PublicationCreate
from popster_sdk.transport import as_json

_CHANNEL_KEYS = ("id", "network", "name", "handle", "tags", "status", "publish_enabled")
_POST_FIELDS = ("channel", "text", "title", "kind", "file", "alt", "at", "tag")


def _time(text: str) -> datetime:
    """Return a time with its zone, so that no computer decides the zone."""
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        msg = "Add the time zone, for example 2027-03-05T08:00:00+01:00."
        raise argparse.ArgumentTypeError(msg)
    return value


def _parser() -> argparse.ArgumentParser:
    parser, sub = console.parser()
    p = sub.add_parser(
        "channels",
        help="List the connected channels, or read the limits and options of one.",
    )
    p.add_argument("channel_id", nargs="?", metavar="CHANNEL_ID")
    p = sub.add_parser("media", help="Upload a picture or a video.")
    media = p.add_subparsers(dest="media_cmd", required=True)
    p = media.add_parser("upload", help="Upload a file of up to 2 GiB.")
    p.add_argument("file", type=Path, metavar="FILE")

    p = sub.add_parser(
        "post",
        help="Check a post and put it in the review queue.",
        description="Upload the files, check the post against the limits of each "
        "channel, and put it in the review queue. This never publishes.",
    )
    p.add_argument(
        "--channel", action="append", metavar="ID", help="Repeat it for each channel."
    )
    p.add_argument("--text", help="The text, or - to read it from stdin.")
    p.add_argument("--title")
    p.add_argument(
        "--kind",
        choices=("video", "reel", "short", "image", "text"),
        help="Default: from the files.",
    )
    p.add_argument(
        "--file",
        action="append",
        type=Path,
        help="A picture or a video. Repeat it for more, in their order.",
    )
    p.add_argument(
        "--alt",
        action="append",
        metavar="TEXT",
        help="The alternative text of a file, in the order of --file.",
    )
    p.add_argument(
        "--at", type=_time, metavar="TIME", help="The proposed time, in ISO 8601."
    )
    p.add_argument("--tag", action="append", metavar="NAME")
    p.add_argument(
        "--json",
        type=Path,
        metavar="FILE",
        help="The complete request, in place of the other options. "
        "Schema: PublicationCreate.",
    )
    p.add_argument(
        "--check",
        action="store_true",
        help="Check without saving a post. Files given with --file are uploaded and kept in the Library.",
    )

    p = sub.add_parser("posts", help="List the posts, or read one.")
    p.add_argument("post_id", nargs="?", metavar="POST_ID")
    p.add_argument(
        "--stage",
        action="append",
        choices=("draft", "review", "rejected", "released"),
    )
    p.add_argument(
        "--status",
        action="append",
        choices=("scheduled", "sending", "published", "failed", "cancelled", "deleted"),
    )
    p.add_argument(
        "--order",
        choices=("time", "time_desc", "updated", "updated_asc", "submitted_asc"),
    )
    p.add_argument("--client-ref", help="Match this client reference exactly.")
    p.add_argument("--updated-since", type=_time, metavar="TIME")
    p.add_argument("--channel", action="append", metavar="ID")
    p.add_argument("--search", metavar="WORDS")
    p.add_argument("--limit", type=int)
    p.add_argument("--cursor", help="The next_cursor of the page before.")

    p = sub.add_parser(
        "inbox", help="List the comments and messages, or read a conversation."
    )
    p.add_argument("item_id", nargs="?", metavar="ITEM_ID")
    p.add_argument(
        "--state", choices=("new", "replied", "ignored", "all"), default="new"
    )
    p.add_argument("--kind", choices=("comment", "mention", "message"))
    p.add_argument("--channel", action="append", metavar="ID")
    p.add_argument("--search", metavar="WORDS")
    p.add_argument("--limit", type=int)
    workspace_export.add_export_parser(sub)
    return parser


def channels(client: PopsterClient, channel_id: str | None) -> object:
    """Return a short list, or one channel with its capabilities and options."""
    rows = as_json(client.list_channels())
    if channel_id is None:
        return [{key: row[key] for key in _CHANNEL_KEYS} for row in rows]
    for row in rows:
        if row["id"] == channel_id:
            return row
    msg = f"No channel {channel_id}. Run `popster channels`."
    raise ValueError(msg)


def _kind(types: list[str]) -> str:
    if not types:
        return "text"
    return "video" if any(kind == "video" for kind in types) else "image"


def _from_options(args: argparse.Namespace, client: PopsterClient) -> dict[str, Any]:
    """Return the request of the options. The files are uploaded first."""
    if not args.channel:
        msg = "Name a channel with --channel. `popster channels` lists them."
        raise ValueError(msg)
    files: list[Path] = args.file or []
    alt: list[str] = args.alt or []
    if len(alt) > len(files):
        msg = "There are more --alt texts than files."
        raise ValueError(msg)
    for path in files:
        if not path.is_file():
            msg = f"No file {path}."
            raise ValueError(msg)
    text = sys.stdin.read() if args.text == "-" else args.text or ""
    stored = [client.upload_media(path) for path in files]
    return {
        "channels": args.channel,
        "text": text,
        "title": args.title or "",
        "kind": args.kind or _kind([media.type for media in stored]),
        "scheduled_at": args.at,
        "tags": args.tag or [],
        "media": [
            MediaReference(id=media.id, alt_text=alt[at] if at < len(alt) else "")
            for at, media in enumerate(stored)
        ],
    }


def _from_file(args: argparse.Namespace) -> dict[str, Any]:
    if any(getattr(args, name) for name in _POST_FIELDS):
        msg = "Put all values in the file of --json, or use only the options."
        raise ValueError(msg)
    data = json.loads(args.json.read_text("utf-8"))
    if not isinstance(data, dict):
        msg = "The file of --json must contain a JSON object."
        raise TypeError(msg)
    if data.get("stage", "review") != "review":
        msg = "`popster post` only fills the review queue. Remove `stage`."
        raise ValueError(msg)
    return data


def post(args: argparse.Namespace, client: PopsterClient) -> tuple[Any, bool]:
    """Check a post and put it in the review queue. Return the answer and success."""
    data = _from_file(args) if args.json else _from_options(args, client)
    request = PublicationCreate.model_validate(
        {"client_ref": f"sdk-{uuid4().hex}", **data, "stage": "review"}
    )
    problems = as_json(client.check_publication(request))["problems"]
    if problems or args.check:
        media = [item.id for item in request.media]
        return {
            "saved": False,
            "problems": problems,
            "media": media,
            "uploaded": media if args.file else [],
        }, not problems
    result = client.create_publication(request)
    saved = as_json(result.publication)
    answer = {
        "saved": result.created,
        "created": result.created,
        **{key: saved[key] for key in ("id", "stage", "scheduled_at")},
    }
    if saved["stage"] == "review":
        answer["review"] = f"{client.api_url}/posts/review"
    return answer, True


def _posts(args: argparse.Namespace, client: PopsterClient) -> object:
    if args.post_id:
        return client.read_publication(args.post_id)
    return client.list_publications(
        stage=args.stage,
        status=args.status,
        order=args.order,
        client_ref=args.client_ref,
        updated_since=args.updated_since,
        channel=args.channel,
        search=args.search,
        limit=args.limit,
        cursor=args.cursor,
    )


def _inbox(args: argparse.Namespace, client: PopsterClient) -> object:
    if args.item_id:
        return client.read_conversation(args.item_id)
    return client.list_inbox(
        state=args.state,
        kind=args.kind,
        channel=args.channel,
        search=args.search,
        limit=args.limit,
    )


def _command(args: argparse.Namespace, client: PopsterClient) -> int:
    """Run a command that only Popster.ai has."""
    match args.cmd:
        case "channels":
            emit(channels(client, args.channel_id))
        case "media":
            emit(as_json(client.upload_media(args.file)))
        case "post":
            answer, success = post(args, client)
            emit(answer)
            return 0 if success else 1
        case "posts":
            emit(as_json(_posts(args, client)))
        case "inbox":
            emit(as_json(_inbox(args, client)))
        case "export":
            summary, code = export_workspace(args, client)
            emit(summary)
            return code
    return 0


def run(argv: list[str] | None = None) -> int:
    """Run one command and return its exit code."""
    return console.run(_parser(), argv, PopsterClient, _command)


def main() -> None:
    """Run the command, then keep the installation up to date."""
    console.main(run)
