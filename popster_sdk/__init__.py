"""Public Python interface to Popster.ai."""

from popster_sdk._base import PopsterError
from popster_sdk.client import PopsterClient

__all__ = ["PopsterClient", "PopsterError"]
