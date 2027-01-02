# Generated from the shared SDK runtime. Do not edit this copy.
"""Find, join or open a public GitHub issue about the product and its tools."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from typing import TYPE_CHECKING, Any
from urllib.parse import urlencode

from .product import PRODUCT
from .screening import PUBLIC, SENSITIVE, looks_like_security

if TYPE_CHECKING:
    import argparse

KINDS = ("bug", "feature", "improvement")
_PAGES = 3
_PAGE_SIZE = 100
_TITLE_LIMIT = 180
_BODY_LIMIT = 6000
_ADDRESS_LIMIT = 7000
_PRIVATE_REPORT = f"{PRODUCT.command} report --kind security --body -"
# fmt: off
_COMMON = frozenset({
    "about", "after", "also", "and", "any", "are", "but",
    "can", "cannot", "does", "for", "from", "has", "have",
    "how", "into", "its", "not", "should", "that", "the",
    "then", "there", "this", "when", "where", "which", "while",
    "with", "without", "you",
})
# fmt: on

__all__ = ["PUBLIC", "SENSITIVE", "add_parser", "looks_like_security", "report"]


def add_parser(sub: Any) -> None:
    """Register the command."""
    p = sub.add_parser(
        "feedback",
        help=f"Search, join or open a public issue about any part of {PRODUCT.name}.",
        description="Without --publish, nothing is sent: the command prints a preview "
        f"and similar issues. Guide: {PRODUCT.site_url}/docs/feedback.md",
    )
    p.add_argument("--search", metavar="WORDS", help="List similar issues only.")
    p.add_argument("--component", choices=tuple(PRODUCT.components))
    p.add_argument("--kind", choices=KINDS)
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


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in _COMMON}


def similar(text: str, limit: int = 5) -> list[dict[str, Any]]:
    """Return the recent issues that share the most words with TEXT."""
    import httpx

    wanted = _words(text)
    found: list[tuple[int, dict[str, Any]]] = []
    with httpx.Client(
        headers={"Accept": "application/vnd.github+json"},
        timeout=20.0,
    ) as client:
        for page in range(1, _PAGES + 1):
            response = client.get(
                f"https://api.github.com/repos/{PRODUCT.repository}/issues",
                params={
                    "state": "all",
                    "sort": "updated",
                    "per_page": _PAGE_SIZE,
                    "page": page,
                },
            )
            response.raise_for_status()
            rows: list[dict[str, Any]] = response.json()
            for row in rows:
                if "pull_request" in row:
                    continue
                title = len(wanted & _words(row["title"]))
                score = 3 * title + len(wanted & _words(row.get("body") or ""))
                if score:
                    found.append((score, row))
            if len(rows) < _PAGE_SIZE:
                break
    found.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "issue": row["number"],
            "title": row["title"],
            "state": row["state"],
            "comments": row["comments"],
            "url": row["html_url"],
        }
        for _, row in found[:limit]
    ]


def _similar_or_note(text: str) -> list[dict[str, Any]] | str:
    import httpx

    try:
        return similar(text)
    except (httpx.HTTPError, ValueError):
        return f"Not available. Look at https://github.com/{PRODUCT.repository}/issues."


def _payload(args: argparse.Namespace, body: str) -> dict[str, str]:
    """Return the exact public content."""
    if args.issue is not None:
        if args.title or args.kind:
            msg = "A comment on --issue takes only --component and --body."
            raise ValueError(msg)
        return {"body": body}
    title = (args.title or "").strip()
    if not (args.component and args.kind and title):
        msg = "A new issue needs --component, --kind, --title and --body."
        raise ValueError(msg)
    if len(title) > _TITLE_LIMIT or "\n" in title:
        msg = f"Give a one-line title of up to {_TITLE_LIMIT} characters."
        raise ValueError(msg)
    return {"title": f"[{args.component} · {args.kind}] {title}", "body": body}


def _form(args: argparse.Namespace, body: str) -> str:
    """Return the page where a user without the GitHub CLI can post the report."""
    base = f"https://github.com/{PRODUCT.repository}/issues"
    if args.issue is not None:
        return f"{base}/{args.issue}"
    query = urlencode(
        {
            "template": "bug.yml" if args.kind == "bug" else "idea.yml",
            "title": args.title.strip(),
            "component": PRODUCT.components[args.component],
            "context": body,
        }
    )
    return (
        f"{base}/new?{query}" if len(query) < _ADDRESS_LIMIT else f"{base}/new/choose"
    )


def _post(path: str, payload: dict[str, str]) -> str:
    env = {**PRODUCT.without_secrets(os.environ), "GH_PROMPT_DISABLED": "1"}
    target = f"repos/{PRODUCT.repository}/{path}"
    try:
        result = subprocess.run(
            [
                "gh",
                "api",
                "--hostname",
                "github.com",
                "--method",
                "POST",
                target,
                "--input",
                "-",
                "--jq",
                ".html_url",
            ],
            text=True,
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            env=env,
            check=False,
            timeout=45,
        )
    except FileNotFoundError:
        msg = (
            "Install the GitHub CLI (https://cli.github.com), or give the user the "
            "`form` link of the preview."
        )
        raise ValueError(msg) from None
    if result.returncode:
        msg = (
            "GitHub refused the report. Check `gh auth status`, and look for the "
            "report on GitHub before you try again. Without a GitHub account, give "
            "the user the `form` link of the preview."
        )
        raise ValueError(msg)
    return result.stdout.strip()


def _report_text(args: argparse.Namespace) -> str:
    """Return the body with the versions, or refuse a text that must stay private."""
    body = (sys.stdin.read() if args.body == "-" else args.body or "").strip()
    if looks_like_security((args.title or "") + "\n" + body):
        msg = f"Report security problems privately with {_PRIVATE_REPORT}."
        raise ValueError(msg)
    if not body or len(body) > _BODY_LIMIT:
        msg = f"Give a body of 1 to {_BODY_LIMIT} characters."
        raise ValueError(msg)
    return (
        f"{body}\n\n---\n{PRODUCT.command} {PRODUCT.version} · {platform.system()} "
        f"· Python {platform.python_version()}"
    )


def report(args: argparse.Namespace) -> dict[str, Any]:
    """Preview a report, or publish exactly the previewed text."""
    if args.search:
        if looks_like_security(args.search):
            msg = f"Skip GitHub search. Use {_PRIVATE_REPORT}."
            raise ValueError(msg)
        return {"similar": similar(args.search)}
    body = _report_text(args)
    payload = _payload(args, body)
    if SENSITIVE.search(PUBLIC.sub("", "\n".join(payload.values()))):
        msg = (
            "Remove credentials, personal details, private links, file paths and "
            "identifiers. Use invented examples."
        )
        raise ValueError(msg)
    identifier = hashlib.sha256(
        json.dumps([args.issue, payload], ensure_ascii=False).encode()
    ).hexdigest()[:20]
    if args.publish is None:
        preview: dict[str, Any] = {**payload, "preview_id": identifier}
        if args.issue is None:
            preview["similar"] = _similar_or_note(payload["title"] + "\n" + body)
        else:
            preview["comment_on"] = args.issue
        preview["form"] = _form(args, body)
        preview["next"] = (
            "This becomes public. Prefer --issue NUMBER when a similar issue has the "
            "same problem. Publish with --publish PREVIEW_ID when the user gave you "
            "standing permission. If not, show them this text and ask."
        )
        return preview
    if args.publish != identifier:
        msg = "The preview does not match. Preview the report again."
        raise ValueError(msg)
    path = "issues" if args.issue is None else f"issues/{args.issue}/comments"
    return {"url": _post(path, payload)}
