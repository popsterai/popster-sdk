# Generated from opendle-lib, src/opendle/sdk/runtime. Do not edit this copy.
"""Install the agent skills into a project, and set up a working folder."""

from __future__ import annotations

import contextlib
import hashlib
import json
from pathlib import Path
from typing import Any, NamedTuple, cast

from .auth import read_json
from .product import PRODUCT

SKILLS = Path(__file__).with_name("skills")
MANIFEST = PRODUCT.manifest
START = f"<!-- {PRODUCT.marker}:start -->"
END = f"<!-- {PRODUCT.marker}:end -->"

_OWNER = (
    f"This block belongs to the `{PRODUCT.command}` command, which updates it. "
    "Write outside it."
)
GUIDE = f"""{START}
## {PRODUCT.name}

{_OWNER}

{PRODUCT.guide.strip()}
{END}"""


class Installed(NamedTuple):
    """The current skills, and those that the user changed and keeps."""

    skills: list[str]
    kept: list[str]


def _hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _manifest(root: Path) -> tuple[str | None, dict[str, str]]:
    """Return the version and the skill hashes of the last installation."""
    data = read_json(root / ".agents" / MANIFEST)
    if isinstance(skills := data.get("skills"), dict):
        return data.get("version"), cast("dict[str, str]", skills)
    return None, data


def install(project: Path) -> Installed:
    """Write the skills of this version. Keep each skill that the user changed."""
    root = project.resolve()
    agents = root / ".agents"
    folder = agents / "skills"
    manifest = agents / MANIFEST
    if any(path.is_symlink() for path in (agents, folder, manifest)):
        msg = "Choose a project with a local .agents directory."
        raise ValueError(msg)
    _, old = _manifest(root)
    shipped = {
        source.parent.name: source.read_bytes()
        for source in sorted(SKILLS.glob(f"{PRODUCT.command}*/SKILL.md"))
    }
    if not shipped:
        msg = f"The installed package has no {PRODUCT.name} skills."
        raise ValueError(msg)
    hashes: dict[str, str] = {}
    kept: list[str] = []
    for name in sorted({*shipped, *old}):
        target = folder / name / "SKILL.md"
        content = shipped.get(name)
        linked = target.is_symlink() or target.parent.is_symlink()
        current = target.read_bytes() if target.is_file() and not linked else None
        untouched = (
            current is None or current == content or _hash(current) == old.get(name)
        )
        if linked or not untouched:
            kept.append(name)
            if name in old:
                hashes[name] = old[name]
        elif content is not None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            hashes[name] = _hash(content)
        elif current is not None:
            # This version has no such skill any more.
            target.unlink()
            with contextlib.suppress(OSError):
                target.parent.rmdir()
    data = {"version": PRODUCT.version, "skills": hashes}
    manifest.write_text(json.dumps(data, indent=2) + "\n", "utf-8")
    return Installed([name for name in shipped if name not in kept], kept)


def _write_guide(root: Path) -> None:
    """Put the current block into AGENTS.md and leave all other text alone."""
    path = root / "AGENTS.md"
    if not path.exists():
        path.write_text(f"# {root.name}\n\n{GUIDE}{PRODUCT.notes}", "utf-8")
        return
    text = path.read_text("utf-8")
    before, start, rest = text.partition(START)
    _, end, after = rest.partition(END)
    if start and not end:
        msg = f"{path} has {START} without {END}. Repair the block."
        raise ValueError(msg)
    new = (
        f"{before}{GUIDE}{after}"
        if start
        else f"{text.rstrip()}\n\n{GUIDE}{PRODUCT.notes}"
    )
    if new != text:
        path.write_text(new, "utf-8")


def _link_claude(root: Path) -> str | None:
    """Let Claude Code read the same rules and skills. Return what to do by hand."""
    memory = root / "CLAUDE.md"
    if not memory.exists() and not memory.is_symlink():
        memory.write_text("@AGENTS.md\n", "utf-8")
    link = root / ".claude" / "skills"
    target = root / ".agents" / "skills"
    if link.resolve() == target.resolve():
        return None
    if not link.exists() and not link.is_symlink():
        link.parent.mkdir(exist_ok=True)
        with contextlib.suppress(OSError):
            link.symlink_to(Path("..", ".agents", "skills"), target_is_directory=True)
            return None
    return f"Link or copy each folder of {target} into {link} for Claude Code."


def setup(folder: Path) -> dict[str, Any]:
    """Make or repair a working folder. A second run changes only what is old."""
    root = folder.expanduser().resolve()
    if root == Path.home().resolve():
        msg = "Choose a folder of its own, not the home folder."
        raise ValueError(msg)
    for path in (root, *(root / name for name in PRODUCT.folders)):
        path.mkdir(parents=True, exist_ok=True)
    installed = install(root)
    _write_guide(root)
    todo = [step] if (step := _link_claude(root)) else []
    ignore = root / ".gitignore"
    if not ignore.exists():
        ignore.write_text(PRODUCT.ignore, "utf-8")
    return {
        "folder": str(root),
        "skills": installed.skills,
        "kept_your_version": installed.kept,
        "todo": todo,
    }


def find_folder(start: Path) -> Path | None:
    """Return the nearest folder with installed skills, from START upwards."""
    return next(
        (
            path
            for path in (start, *start.parents)
            if (path / ".agents" / MANIFEST).is_file()
        ),
        None,
    )


def is_current(root: Path) -> bool:
    """Tell whether this version of the package wrote the skills of a folder."""
    return _manifest(root)[0] == PRODUCT.version


def refresh(root: Path) -> Installed:
    """Bring the skills and the block of a folder to this version."""
    installed = install(root)
    agents = root / "AGENTS.md"
    if agents.is_file() and START in agents.read_text("utf-8"):
        _write_guide(root)
    return installed
