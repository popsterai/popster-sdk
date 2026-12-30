# Generated from opendle-lib, src/opendle/sdk/runtime. Do not edit this copy.
"""HTTP transport of the client: token auth, retries, and errors."""

from __future__ import annotations

import json
import os
import time
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Self, cast
from urllib.parse import quote

import httpx
from pydantic import BaseModel, TypeAdapter

from .auth import LoginError, api_origin, stored_login
from .product import PRODUCT

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping

RETRY_STATUS = frozenset({429, 502, 503, 504})
_RETRY_METHODS = frozenset({"GET", "HEAD", "PUT", "DELETE"})
_API = "/api/v1/"


class ApiError(RuntimeError):
    """A failed request. `status_code` is 0 for a transport error."""

    def __init__(self, method: str, path: str, status_code: int, detail: str) -> None:
        """Keep the request and the error detail of the server."""
        super().__init__(f"{method} {path} failed ({status_code}): {detail}")
        self.method = method
        self.path = path
        self.status_code = status_code
        self.detail = detail


def _field_error(item: Mapping[str, Any]) -> str:
    """Return one refused field as `payload.image.width: the reason`."""
    where = [str(part) for part in item["loc"]]
    if where[:1] == ["body"]:
        where = where[1:]
    return f"{'.'.join(where)}: {item['msg']}" if where else str(item["msg"])


def error_detail(response: httpx.Response) -> str:
    """Return the reason of a refusal as text."""
    try:
        data: Any = response.json()
    except ValueError:
        return response.text[:500]
    detail: Any = data
    if isinstance(data, dict):
        detail = cast("dict[str, Any]", data).get("detail", data)
    if isinstance(detail, list) and detail:
        try:
            return "; ".join(
                _field_error(item) for item in cast("list[dict[str, Any]]", detail)
            )[:2000]
        except (KeyError, TypeError):
            pass
    return detail if isinstance(detail, str) else json.dumps(detail)[:2000]


def segment(value: object) -> str:
    """Return VALUE quoted as one URL path segment."""
    return quote(str(value), safe="")


def request_body[M: BaseModel](model: type[M], value: M | Mapping[str, Any]) -> M:
    """Return VALUE as MODEL. A mapping must pass the model checks."""
    return value if isinstance(value, model) else model.model_validate(value)


def json_object(data: object) -> dict[str, Any]:
    """Return a JSON object answer."""
    if not isinstance(data, dict):
        msg = f"{PRODUCT.name} sent {type(data).__name__}, expected a JSON object."
        raise TypeError(msg)
    return cast("dict[str, Any]", data)


def answer(kind: Any, data: object) -> Any:
    """Return DATA as KIND, for example `list[SomeModel]`."""
    return TypeAdapter[Any](kind).validate_python(data)


def as_json(value: object) -> Any:
    """Return response models as JSON-ready data with the field names of the API."""
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json", by_alias=True)
    if isinstance(value, list):
        return [as_json(item) for item in cast("list[object]", value)]
    return value


class Transport(ABC):
    """One HTTP connection pool with the access of one workspace."""

    def __init__(
        self,
        api_url: str,
        api_token: str | httpx.Auth,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout_s: float = 60.0,
        retries: int = 3,
        backoff_s: float = 0.5,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """Connect to API_URL (the origin of the app, without `/api/v1`).

        API_TOKEN is a workspace token, or the `StoredLogin` of the sign-in.

        TRANSPORT replaces the HTTP transport, for example
        `httpx.MockTransport` in tests. A GET, PUT, or DELETE, and a request
        with an `idempotency_key` or a `client_ref`, is sent again after a
        transport error or a 429, 502, 503, or 504 answer, at most RETRIES
        times.
        """
        self.api_url: str = api_url.rstrip("/")
        self.retries = retries
        self.backoff_s = backoff_s
        self._sleep = sleep
        headers = {"Accept": "application/json"}
        auth = None
        if isinstance(api_token, str):
            headers["Authorization"] = f"Bearer {api_token}"
        else:
            auth = api_token
        self._http = httpx.Client(
            base_url=self.api_url,
            headers=headers,
            auth=auth,
            timeout=httpx.Timeout(timeout_s, connect=10.0),
            trust_env=False,
            transport=transport,
        )

    @classmethod
    def from_env(cls, **options: Any) -> Self:
        """Use the token of the environment when it is set, else the sign-in.

        The variables have the prefix of the product: `<PREFIX>_API_TOKEN`, and
        `<PREFIX>_API_URL` for another origin than the public app.
        """
        url = api_origin()
        token = os.environ.get(PRODUCT.variable("API_TOKEN"), "").strip()
        if token:
            return cls(url, token, **options)
        login = stored_login(url)
        if login is None:
            msg = f"Not signed in to {url}. Run `{PRODUCT.command} login`."
            raise LoginError(msg)
        return cls(url, login, **options)

    @abstractmethod
    def whoami(self) -> dict[str, Any]:
        """Return who the client acts for, for `login`, `whoami` and `doctor`."""

    @abstractmethod
    def report_scope(self) -> list[str]:
        """Return the IDs that a report preview belongs to: workspace and user."""

    def close(self) -> None:
        """Close the connection pool."""
        self._http.close()

    def __enter__(self) -> Self:
        """Return the client for a `with` block."""
        return self

    def __exit__(self, *_exc: object) -> None:
        """Close the connection pool."""
        self.close()

    def _error(
        self,
        method: str,
        path: str,
        status_code: int,
        detail: str,
        response: httpx.Response | None = None,
    ) -> ApiError:
        """Return the error of a failed request. An SDK can return its own class."""
        return ApiError(method, path, status_code, detail)

    def _send(
        self,
        method: str,
        path: str,
        *,
        retry: bool,
        params: Mapping[str, Any] | httpx.QueryParams | None = None,
        json_body: Any = None,
        content: bytes | Iterator[bytes] | None = None,
        headers: Mapping[str, str] | None = None,
        ok_status: frozenset[int] = frozenset(),
        timeout_s: float | None = None,
    ) -> httpx.Response:
        """Send one request and return a success answer or an OK_STATUS answer."""
        if not path.startswith(_API) or "\\" in path:
            msg = f"A {PRODUCT.name} request must use a relative API path."
            raise ValueError(msg)
        attempt = 0
        while True:
            last = not retry or attempt >= self.retries
            try:
                response = self._http.request(
                    method,
                    path,
                    params=params,
                    json=json_body,
                    content=content,
                    headers=headers,
                    timeout=(
                        httpx.USE_CLIENT_DEFAULT
                        if timeout_s is None
                        else httpx.Timeout(timeout_s, connect=10.0)
                    ),
                )
            except httpx.TransportError as exc:
                if last:
                    detail = f"{type(exc).__name__}: {exc}"
                    raise self._error(method, path, 0, detail) from exc
            else:
                if last or response.status_code not in RETRY_STATUS:
                    if response.is_success or response.status_code in ok_status:
                        return response
                    raise self._error(
                        method,
                        path,
                        response.status_code,
                        error_detail(response),
                        response,
                    )
            self._sleep(self.backoff_s * 2**attempt)
            attempt += 1

    def _call(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        body: BaseModel | None = None,
    ) -> Any:
        """Send one API request and return the decoded JSON answer, or None."""
        payload = (
            None
            if body is None
            else body.model_dump(mode="json", by_alias=True, exclude_unset=True)
        )
        retry = method in _RETRY_METHODS or bool(
            payload and (payload.get("idempotency_key") or payload.get("client_ref"))
        )
        query = {k: v for k, v in (params or {}).items() if v is not None}
        response = self._send(
            method, path, retry=retry, params=query or None, json_body=payload
        )
        return response.json() if response.content else None

    def request(
        self,
        method: str,
        path: str,
        data: object = None,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        """Send a request to any route of the public API reference.

        PATH can have a query instead of PARAMS, and can leave out `/api/v1`.
        Only a GET is sent again after a failure.
        """
        method = method.upper()
        path = "/" + path.lstrip("/")
        if not path.startswith(_API):
            path = _API + path[1:]
        path, _, query = path.partition("?")
        response = self._send(
            method,
            path,
            retry=method == "GET",
            params=httpx.QueryParams(query) if query else params,
            json_body=data,
        )
        return response.json() if response.content else None
