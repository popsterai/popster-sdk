"""The names, the addresses and the texts of Popster.ai for the shared modules."""

from __future__ import annotations

from popster_sdk.product_type import Product

GUIDE = """\
- This folder is for social media posts in Popster.ai: https://app.popster.ai.
  Documentation for agents: https://popster.ai/llms.txt
- Read the `popster` skill in `.agents/skills` before you work in Popster.ai.
  Use the `popster` MCP server for channels, posts, the inbox and analytics, and
  the `popster` command for large files and setup. `popster doctor` finds
  problems.
- Follow the voice, the languages and the rhythm that the user wrote below.
- Put each post in the review queue. Only the user approves, publishes, replies
  and deletes.
- When something in Popster.ai fails, confuses you, needs a workaround or is
  missing, report it with the `popster-feedback` skill, also when it is small.
- When the user corrects you or a task repeats, save the rule below this block
  or as a skill in `.agents/skills/<name>/SKILL.md`."""

NOTES = """

## Voice

Not filled in yet. Ask who the posts are for and how they sound, then replace
this line.

## Languages and rhythm

Not filled in yet. Name the languages, the channels, the days and the times.

## Never

Not filled in yet. Name what no post may show or say.

## Permissions

- Public GitHub issues about Popster.ai: ask each time
"""

PRODUCT = Product(
    name="Popster.ai",
    command="popster",
    environment="POPSTER",
    package="popster-sdk",
    app_url="https://app.popster.ai",
    site_url="https://popster.ai",
    repository="popsterai/popster-sdk",
    marker="popster.ai",
    manifest=".popster-sdk.json",
    guide=GUIDE,
    notes=NOTES,
    ignore=".env*\nmedia/\n",
    folders=("media",),
    components={
        "app": "Popster.ai app",
        "sdk": "Python SDK or CLI",
        "mcp": "MCP server or API",
        "skills": "Agent skills",
        "docs": "Documentation",
    },
    client_check="The MCP server `popster` is connected and `popster_read_access` "
    "names the same workspace.",
)
