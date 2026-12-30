# Generated from opendle-lib, src/opendle/sdk/runtime. Do not edit this copy.
"""The names, the addresses and the texts that differ between the SDKs."""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib.metadata import version
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping


@dataclass(frozen=True, slots=True, kw_only=True)
class Product:
    """One product and its SDK."""

    name: str
    """The product name in text."""
    command: str
    """The command. Its skills and its configuration folder use the same name."""
    environment: str
    """The start of the environment variables, without the underscore."""
    package: str
    """The name of the Python distribution."""
    app_url: str
    site_url: str
    repository: str
    """The GitHub repository, `owner/name`. It is also the public issue tracker."""
    marker: str
    """The name in the marks around the block in AGENTS.md."""
    manifest: str
    """The file in `.agents` that records the installed skills."""
    guide: str
    """The rules in the block of AGENTS.md."""
    notes: str
    """The text after the block in a new AGENTS.md. The user and the agent own it."""
    ignore: str
    """The `.gitignore` of a new working folder."""
    folders: tuple[str, ...] = ()
    """The folders to make in a working folder."""
    components: Mapping[str, str] = field(default_factory=dict[str, str])
    """The parts that a public issue can name, and their text in the issue form."""
    client_check: str
    """What the user must check in the MCP client."""
    private_environments: tuple[str, ...] = ()
    """More prefixes of variables that no other program may get."""

    @property
    def version(self) -> str:
        """Return the installed version of the SDK."""
        return version(self.package)

    @property
    def install_source(self) -> str:
        """Return the address of the newest release for `uv tool install`."""
        return f"git+https://github.com/{self.repository}@stable"

    def variable(self, name: str) -> str:
        """Return the name of an environment variable of the SDK."""
        return f"{self.environment}_{name}"

    def without_secrets(self, environment: Mapping[str, str]) -> dict[str, str]:
        """Return the environment for another program, without credentials."""
        private = (self.variable(""), *self.private_environments)
        return {k: v for k, v in environment.items() if not k.startswith(private)}
