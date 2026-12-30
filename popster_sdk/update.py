# Generated from opendle-lib, src/opendle/sdk/runtime. Do not edit this copy.
"""Keep the command and the skills of a working folder up to date.

The newest release is the branch `stable`. A command looks for it once a day,
after its own work, and only when `uv tool install` made the installation. The
variable `<PREFIX>_NO_UPDATE=1` turns this off.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from importlib.metadata import distribution
from pathlib import Path
from typing import Any

from . import auth, install
from .product import PRODUCT

_DAY_S = 86400


def _run(*command: str, timeout_s: float) -> str:
    """Run a program without the credentials of the user."""
    env = {**PRODUCT.without_secrets(os.environ), "GIT_TERMINAL_PROMPT": "0"}
    result = subprocess.run(
        command, capture_output=True, text=True, env=env, check=False, timeout=timeout_s
    )
    if result.returncode:
        lines = result.stderr.strip().splitlines() or ["no output"]
        msg = f"`{command[0]}` failed: {lines[-1]}"
        raise ValueError(msg)
    return result.stdout


def managed() -> bool:
    """Tell whether `uv tool install` made this installation."""
    return (Path(sys.prefix) / "uv-receipt.toml").is_file()


def installed_commit() -> str | None:
    """Return the Git commit of this installation."""
    text = distribution(PRODUCT.package).read_text("direct_url.json")
    info: dict[str, Any] = json.loads(text) if text else {}
    commit = info.get("vcs_info", {}).get("commit_id")
    return commit if isinstance(commit, str) else None


def newest_commit() -> str:
    """Return the commit of the newest release."""
    repository = f"https://github.com/{PRODUCT.repository}"
    listed = _run("git", "ls-remote", repository, "refs/heads/stable", timeout_s=20)
    if not listed:
        msg = f"{repository} has no stable release."
        raise ValueError(msg)
    return listed.split()[0]


def update() -> dict[str, Any]:
    """Install the newest release. The next command runs it."""
    source = PRODUCT.install_source
    if not managed():
        msg = f"This is not a uv tool. Install it with: uv tool install '{source}'"
        raise ValueError(msg)
    current, newest = installed_commit(), newest_commit()
    if current == newest:
        return {"version": PRODUCT.version, "updated": False}
    uv = shutil.which("uv")
    if uv is None:
        msg = "Install uv: https://docs.astral.sh/uv/"
        raise ValueError(msg)
    _run(uv, "tool", "install", "--force", "--reinstall", source, timeout_s=180)
    return {"previous": PRODUCT.version, "updated": True, "commit": newest}


def _due() -> bool:
    """Tell whether the daily check is due, and count this one."""
    path = auth.config_dir() / "update.json"
    if time.time() - float(auth.read_json(path).get("checked_at", 0)) < _DAY_S:
        return False
    auth.write_private(path, {"checked_at": time.time()})
    return True


def _say(text: str) -> None:
    print(f"{PRODUCT.command}: {text}", file=sys.stderr)


def after_command() -> None:
    """Refresh old skills, then look for a new release. Never fail a command."""
    if os.environ.get(PRODUCT.variable("NO_UPDATE")) or os.environ.get("CI"):
        return
    try:
        folder = install.find_folder(Path.cwd())
        if folder and not install.is_current(folder):
            kept = install.refresh(folder).kept
            note = f" Kept your version of {', '.join(kept)}." if kept else ""
            _say(f"updated the skills in {folder}.{note}")
        if managed() and _due() and update()["updated"]:
            _say("installed a new version.")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        _say(f"the automatic update did not run: {exc}")
