# Generated from the shared SDK runtime. Do not edit this copy.
"""Keep the command and the skills of a working folder up to date.

The newest release is the branch `stable`. Once a day a command starts a check
in another process and does not wait for it: GitHub can be slow or absent. The
next command finds the answer and installs the release after its own work. Only
an installation of `uv tool install` does this, and the variable
`<PREFIX>_NO_UPDATE=1` turns it off.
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
# The automatic installation must not hold a command for long.
_AUTOMATIC_INSTALL_S = 60.0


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


def _install(timeout_s: float) -> None:
    uv = shutil.which("uv")
    if uv is None:
        msg = "Install uv: https://docs.astral.sh/uv/"
        raise ValueError(msg)
    source = PRODUCT.install_source
    _run(uv, "tool", "install", "--force", "--reinstall", source, timeout_s=timeout_s)


def update() -> dict[str, Any]:
    """Install the newest release. The next command runs it."""
    if not managed():
        source = PRODUCT.install_source
        msg = f"This is not a uv tool. Install it with: uv tool install '{source}'"
        raise ValueError(msg)
    newest = newest_commit()
    if installed_commit() == newest:
        return {"version": PRODUCT.version, "updated": False}
    _install(180)
    return {"previous": PRODUCT.version, "updated": True, "commit": newest}


def _state() -> Path:
    return auth.config_dir() / "update.json"


def check() -> None:
    """Record the newest release for the next command."""
    state = auth.read_json(_state())
    auth.write_private(_state(), {**state, "newest": newest_commit()})


def _start_check() -> None:
    """Run `check` in a process that outlives this one and has no output."""
    subprocess.Popen(
        [sys.executable, "-P", "-m", __name__],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def _automatic() -> None:
    """Install the release that a check found, or start the daily check."""
    state = auth.read_json(_state())
    newest = state.get("newest")
    if newest is None and time.time() - float(state.get("checked_at", 0)) < _DAY_S:
        return
    # Also after a failure, the next try is in a day.
    auth.write_private(_state(), {"checked_at": time.time()})
    if newest is None:
        _start_check()
    elif newest != installed_commit():
        _say("installing a new version.")
        _install(_AUTOMATIC_INSTALL_S)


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
        if managed():
            _automatic()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        _say(f"the automatic update did not run: {exc}")


if __name__ == "__main__":
    check()
