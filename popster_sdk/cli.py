"""The `popster` command of Popster.ai."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

from popster_sdk.product import PRODUCT

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from popster_sdk.client import PopsterClient
    from popster_sdk.models import MediaView

_CHANNEL_KEYS = ("id", "network", "name", "handle", "tags", "status", "publish_enabled")
_POST_FIELDS = ("channel", "text", "title", "kind", "file", "alt", "at", "tag")
_LOCAL_COMMANDS = frozenset({"setup", "skills", "logout", "update", "feedback"})
_FEEDBACK_KINDS = ("bug", "feature", "improvement")
_EXPORT_MOST_DOWNLOADS = 16
# The seconds between two lines about an upload, and about its interruption.
_REPORT_S = 10.0
_REPORT_RETRY_S = 30.0


class _VersionAction(argparse.Action):
    """Print the installed version only when `--version` is requested."""

    def __init__(
        self,
        option_strings: Sequence[str],
        dest: str = argparse.SUPPRESS,
        default: str = argparse.SUPPRESS,
        help: str = "show program's version number and exit",
    ) -> None:
        super().__init__(
            option_strings=option_strings,
            dest=dest,
            default=default,
            nargs=0,
            help=help,
        )

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: object,
        option_string: str | None = None,
    ) -> None:
        print(PRODUCT.version)
        parser.exit()


def _emit(data: object) -> None:
    """Print one JSON value."""
    import json

    print(json.dumps(data, indent=2, ensure_ascii=False, default=str))


def _time(text: str) -> datetime:
    """Return a time with its zone, so that no computer decides the zone."""
    from datetime import datetime

    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        msg = "Add the time zone, for example 2027-03-05T08:00:00+01:00."
        raise argparse.ArgumentTypeError(msg)
    return value


def _shared_parser() -> tuple[argparse.ArgumentParser, Any]:
    """Build the shared commands without importing transport or models."""
    root = argparse.ArgumentParser(
        prog=PRODUCT.command,
        description=f"Work with {PRODUCT.name}. "
        f"Documentation: {PRODUCT.site_url}/llms.txt",
    )
    root.add_argument("--version", action=_VersionAction)
    sub = root.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("setup", help="Make or repair a working folder for an agent.")
    p.add_argument("folder", type=Path, nargs="?", default=Path())
    p = sub.add_parser("login", help="Sign in with the browser.")
    p.add_argument(
        "--remote",
        action="store_true",
        help="The browser is on another computer: print the link and stop.",
    )
    p.add_argument(
        "--finish", metavar="ADDRESS", help="Use the address that the browser shows."
    )
    sub.add_parser("logout", help="End the sign-in of this computer.")
    sub.add_parser("doctor", help="Check the setup and say what is missing.")
    sub.add_parser("update", help="Install the newest version now.")
    sub.add_parser("whoami", help="Show the workspace and what you can do in it.")
    p = sub.add_parser(
        "api",
        help="Send a request to any API route.",
        description=f"Routes: {PRODUCT.site_url}/docs/api-reference.md",
    )
    p.add_argument("method", choices=("get", "post", "patch", "put", "delete"))
    p.add_argument("path", help="The route, with or without /api/v1, and its query.")
    p.add_argument("--data", metavar="JSON", help="Request body, or - for stdin.")
    p = sub.add_parser("skills", help="Install only the agent skills.")
    p.add_argument("action", choices=("install",))
    p.add_argument("--project", type=Path, default=Path.cwd())

    p = sub.add_parser(
        "reports",
        help="Read your private reports or find documentation and published issues.",
    )
    target = p.add_mutually_exclusive_group()
    target.add_argument(
        "--search",
        metavar="KEYWORDS",
        help="Use short, non-sensitive terms. Search terms go in the request URL.",
    )
    target.add_argument("--report", metavar="ID", help="Read one of your reports.")
    target.add_argument("--issue", metavar="ID", help="Read a published issue.")
    target.add_argument(
        "--view", choices=("mine", "issues", "features"), default="mine"
    )
    p.add_argument("--offset", type=int, default=0)

    p = sub.add_parser(
        "report",
        help="Preview a private report, follow a known issue or reply.",
        description=f"Show a private {PRODUCT.name} report before sending. Keep "
        "private content, identifiers and credentials out.",
    )
    target = p.add_mutually_exclusive_group()
    target.add_argument("--issue", metavar="ID", help="Follow this published issue.")
    target.add_argument(
        "--reply", metavar="ID", help="Add a private reply to a report."
    )
    p.add_argument(
        "--kind",
        choices=("bug", "feature", "improvement", "question", "security"),
        default="bug",
        help="Choose security to keep a report out of matching and AI review.",
    )
    p.add_argument("--component", default="", help="Affected feature or tool.")
    p.add_argument("--body", default="", help="Description or reply, or - for stdin.")
    p.add_argument(
        "--allow-ai",
        action="store_true",
        help="Only with permission, let OpenAI review this redacted report.",
    )
    p.add_argument(
        "--send",
        metavar="PREVIEW_ID",
        help="Send exactly the preview after obtaining the required approval.",
    )

    p = sub.add_parser(
        "feedback",
        help=f"Search, join or open a public issue about any part of {PRODUCT.name}.",
        description="Without --publish, nothing is sent: the command prints a preview "
        f"and similar issues. Guide: {PRODUCT.site_url}/docs/feedback.md",
    )
    p.add_argument("--search", metavar="WORDS", help="List similar issues only.")
    p.add_argument("--component", choices=tuple(PRODUCT.components))
    p.add_argument("--kind", choices=_FEEDBACK_KINDS)
    p.add_argument("--title")
    p.add_argument("--body", help="The report, or - to read it from stdin.")
    p.add_argument(
        "--issue",
        type=int,
        metavar="NUMBER",
        help="Add --body as a comment to this issue instead of a new one.",
    )
    p.add_argument(
        "--publish",
        metavar="PREVIEW_ID",
        help="Send the previewed text with your GitHub CLI account.",
    )
    return root, sub


def _add_export_parser(sub: Any) -> argparse.ArgumentParser:
    """Register `export` without importing workspace_export or httpx."""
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
        help=f"Parallel media downloads, 1-{_EXPORT_MOST_DOWNLOADS} (default: 4).",
    )
    p.add_argument(
        "--quiet", action="store_true", help="Hide the progress lines on stderr."
    )
    return p


def _parser() -> argparse.ArgumentParser:
    parser, sub = _shared_parser()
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
    _add_export_parser(sub)
    return parser


class _UploadReport:
    """Tell on stderr how a long upload goes. A short one has no output."""

    def __init__(self, path: Path) -> None:
        self.name = path.name
        self.told = time.monotonic()
        self.percent = 0
        self.stopped = False

    def _say(self, text: str) -> None:
        self.told = time.monotonic()
        print(f"{PRODUCT.command}: {self.name}: {text}", file=sys.stderr, flush=True)

    def progress(self, sent: int, total: int) -> None:
        """Tell the progress each 10 seconds, and after an interruption."""
        self.percent = sent * 100 // total
        if self.stopped or time.monotonic() - self.told >= _REPORT_S:
            again = "continues, " if self.stopped else ""
            self.stopped = False
            self._say(f"{again}{self.percent}% of {total / 1e6:.0f} MB sent")

    def retry(self, reason: str, left: float) -> None:
        """Tell an interruption at once, and then that it goes on."""
        if self.stopped and time.monotonic() - self.told < _REPORT_RETRY_S:
            return
        still = "still " if self.stopped else ""
        self.stopped = True
        self._say(
            f"{still}interrupted at {self.percent}%: {reason.rstrip('.')}. "
            f"Trying again for up to {left:.0f} s."
        )


def _upload(client: PopsterClient, path: Path) -> MediaView:
    """Upload a file. The same command continues it after a failure."""
    report = _UploadReport(path)
    return client.upload_media(
        path, on_progress=report.progress, on_retry=report.retry, resume=True
    )


def channels(client: PopsterClient, channel_id: str | None) -> object:
    """Return a short list, or one channel with its capabilities and options."""
    from popster_sdk.transport import as_json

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
    stored = [_upload(client, path) for path in files]
    from popster_sdk.models import MediaReference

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
    import json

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
    from uuid import uuid4

    from popster_sdk.models import PublicationCreate
    from popster_sdk.transport import as_json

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
            _emit(channels(client, args.channel_id))
        case "media":
            from popster_sdk.transport import as_json

            _emit(as_json(_upload(client, args.file)))
        case "post":
            answer, success = post(args, client)
            _emit(answer)
            return 0 if success else 1
        case "posts":
            from popster_sdk.transport import as_json

            _emit(as_json(_posts(args, client)))
        case "inbox":
            from popster_sdk.transport import as_json

            _emit(as_json(_inbox(args, client)))
        case "export":
            from popster_sdk.export_workspace import export_workspace

            summary, code = export_workspace(args, client)
            _emit(summary)
            return code
    return 0


def _run_local(args: argparse.Namespace) -> int:
    """Run a command that does not need the API client or Pydantic models."""
    import subprocess

    try:
        match args.cmd:
            case "setup":
                from popster_sdk.install import setup

                _emit(setup(args.folder))
            case "skills":
                from popster_sdk.install import install

                _emit(install(args.project)._asdict())
            case "logout":
                from popster_sdk import auth

                _emit({"signed_out": auth.logout(auth.api_origin())})
            case "update":
                from popster_sdk import update

                _emit(update.update())
            case "feedback":
                from popster_sdk import feedback

                _emit(feedback.report(args))
    except (TypeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"{PRODUCT.command}: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        httpx = sys.modules.get("httpx")
        if httpx is not None and isinstance(exc, httpx.HTTPError):
            print(f"{PRODUCT.command}: {exc}", file=sys.stderr)
            return 1
        raise
    return 0


def run(argv: list[str] | None = None) -> int:
    """Run one command and return its exit code."""
    parser = _parser()
    args = parser.parse_args(argv)
    if args.cmd in _LOCAL_COMMANDS:
        return _run_local(args)
    from popster_sdk import console
    from popster_sdk.client import PopsterClient

    return console.run(parser, argv, PopsterClient, _command)


def main() -> None:
    """Run the command, then keep the installation up to date."""
    code = run()
    sys.stdout.flush()
    if (
        sys.argv[1:2] != ["update"]
        and not os.environ.get(PRODUCT.variable("NO_UPDATE"))
        and not os.environ.get("CI")
    ):
        from popster_sdk import update

        update.after_command()
    raise SystemExit(code)
