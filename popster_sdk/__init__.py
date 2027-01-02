"""Public Python interface to Popster.ai."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from popster_sdk._base import PopsterError
    from popster_sdk.client import PopsterClient

__all__ = ["PopsterClient", "PopsterError"]


def __getattr__(name: str) -> object:
    if name == "PopsterClient":
        from popster_sdk.client import PopsterClient

        globals()[name] = PopsterClient
        return PopsterClient
    if name == "PopsterError":
        from popster_sdk._base import PopsterError

        globals()[name] = PopsterError
        return PopsterError
    msg = f"module {__name__!r} has no attribute {name!r}"
    raise AttributeError(msg)


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})
