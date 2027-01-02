# Generated from the shared SDK runtime. Do not edit this copy.
"""Private reports to the team of the product: find help, preview, send, follow."""

from __future__ import annotations

import hashlib
import json
import sys
from typing import TYPE_CHECKING, Any

from .product import PRODUCT
from .screening import SENSITIVE, looks_like_security

if TYPE_CHECKING:
    import argparse

    from .transport import Transport

_PATH = "/api/v1/reports"
_QUERY_LIMIT = 160
_REPORT_LIMIT = 3000
_REPLY_LIMIT = 2000
_COMPONENT_LIMIT = 80


def add_parsers(sub: Any) -> None:
    """Register `reports` and `report`."""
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


def _read(client: Transport, **query: object) -> dict[str, Any]:
    from .transport import json_object

    params = {key: value for key, value in query.items() if value is not None}
    return json_object(client.request("GET", _PATH, params=params))


def list_reports(args: argparse.Namespace, client: Transport) -> dict[str, Any]:
    """Never copy a full report into a search URL."""
    query = args.search
    if query and looks_like_security(query):
        msg = (
            "Skip search for security problems. "
            f"Use {PRODUCT.command} report --kind security --body -."
        )
        raise ValueError(msg)
    if query is not None and (
        not query.strip() or len(query) > _QUERY_LIMIT or SENSITIVE.search(query)
    ):
        msg = "Search with short, non-sensitive keywords."
        raise ValueError(msg)
    return _read(
        client,
        view="search" if query else args.view,
        q=query,
        report_id=args.report,
        issue_id=args.issue,
        offset=args.offset,
    )


def _checked_text(args: argparse.Namespace) -> str:
    """Return the message, or refuse one that is empty, too long or private."""
    text: str = sys.stdin.read(_REPORT_LIMIT + 1) if args.body == "-" else args.body
    if not text.strip() and not args.issue:
        msg = "Describe the problem with --body or follow an issue with --issue."
        raise ValueError(msg)
    limit = _REPLY_LIMIT if args.reply else _REPORT_LIMIT
    if len(text) > limit or len(args.component) > _COMPONENT_LIMIT:
        msg = (
            "Use up to 3,000 characters for reports, 2,000 for replies and 80 for the "
            "component."
        )
        raise ValueError(msg)
    if SENSITIVE.search(text + "\n" + args.component):
        msg = "Remove private details, links, credentials and identifiers."
        raise ValueError(msg)
    return text


def _checked_policy(
    args: argparse.Namespace, client: Transport, *, security: bool
) -> str:
    """Return the agent policy of the user, or refuse what it does not allow."""
    if security and (args.allow_ai or args.issue):
        msg = "Security reports cannot use --allow-ai or --issue."
        raise ValueError(msg)
    if args.allow_ai and (args.issue or args.reply):
        msg = "AI review is available only for a new report."
        raise ValueError(msg)
    answer = _read(
        client,
        view="mine" if security else "issues",
        issue_id=args.issue,
        report_id=args.reply,
    )
    policy = str(answer["agent_policy"])
    if policy == "never":
        msg = "The user has disabled agent reports."
        raise ValueError(msg)
    if args.allow_ai and not answer["ai_enabled"]:
        msg = (
            "AI review is currently unavailable. Omit --allow-ai to report without it."
        )
        raise ValueError(msg)
    return policy


def report(args: argparse.Namespace, client: Transport) -> dict[str, Any]:
    """Bind a private send to the exact preview, destination and current policy."""
    text = _checked_text(args)
    security = args.kind == "security" or looks_like_security(text)
    policy = _checked_policy(args, client, security=security)
    body: dict[str, Any] = {"body": text.strip()}
    if args.reply:
        body["report_id"] = args.reply
        if security:
            body["kind"] = "security"
    elif args.issue:
        body["issue_id"] = args.issue
    else:
        body.update(
            kind="security" if security else args.kind,
            component=args.component,
            allow_ai=args.allow_ai,
        )
    scope = [client.api_url, *client.report_scope(), policy]
    preview = hashlib.sha256(
        json.dumps([scope, body], ensure_ascii=False).encode()
    ).hexdigest()[:20]
    ask = policy == "ask" or args.allow_ai
    if args.send is None:
        return {
            "report": body,
            "preview_id": preview,
            "agent_policy": policy,
            "next": (
                "Show this exact report and get permission before using "
                "--send PREVIEW_ID."
                if ask
                else "Use --send PREVIEW_ID to send this private report."
            ),
        }
    if args.send != preview:
        msg = "The report, destination or permission changed. Preview again."
        raise ValueError(msg)
    from .transport import json_object

    return json_object(client.request("POST", _PATH, {**body, "confirmed": ask}))
