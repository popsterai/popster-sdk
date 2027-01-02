"""The base of the generated methods: the shared transport with Popster errors."""

from __future__ import annotations

from typing import TYPE_CHECKING

from popster_sdk.product import PRODUCT
from popster_sdk.transfer import UploadClient
from popster_sdk.transport import ApiError
from popster_sdk.transport import answer as _answer
from popster_sdk.transport import json_object as _object
from popster_sdk.transport import request_body as _body
from popster_sdk.transport import segment as _segment

if TYPE_CHECKING:
    import httpx

    from popster_sdk.models import Problem

__all__ = ["BaseClient", "PopsterError", "_answer", "_body", "_object", "_segment"]


class PopsterError(ApiError):
    """A failed request. `status_code` is 0 for a transport error.

    `problems` has each reason with its channel, field and code.
    """

    def __init__(
        self,
        method: str,
        path: str,
        status_code: int,
        detail: str,
        *,
        problems: list[Problem] | None = None,
    ) -> None:
        """Keep the request and the reasons."""
        super().__init__(method, path, status_code, detail)
        self.problems = problems or []


def _problems(response: httpx.Response | None) -> list[Problem]:
    if response is None:
        return []
    from pydantic import ValidationError

    from popster_sdk.models import PublicationProblems

    try:
        return PublicationProblems.model_validate_json(response.content).problems
    except ValidationError:
        return []


def _line(problem: Problem) -> str:
    where = " ".join(part for part in (problem.channel, problem.field) if part)
    text = f"{problem.message} [{problem.code}]"
    return f"{where}: {text}" if where else text


class BaseClient(UploadClient):
    """One HTTP connection pool to Popster.ai with the access of one workspace."""

    product_name = PRODUCT.name

    def _error(
        self,
        method: str,
        path: str,
        status_code: int,
        detail: str,
        response: httpx.Response | None = None,
    ) -> PopsterError:
        """Return the error with the problems that the API names."""
        problems = _problems(response)
        if problems:
            detail = "; ".join(_line(problem) for problem in problems)
        return PopsterError(method, path, status_code, detail, problems=problems)
