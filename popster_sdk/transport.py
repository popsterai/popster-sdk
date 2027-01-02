# Generated from the shared SDK runtime. Do not edit this copy.
"""HTTP transport of the client: token auth, retries, and errors."""

from __future__ import annotations

import functools
import hashlib
import importlib
import json
import os
import random
import re
import time
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast
from urllib.parse import quote

import httpx

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping
    from pathlib import Path

    from pydantic import BaseModel, TypeAdapter

RETRY_STATUS = frozenset({429, 502, 503, 504})
_RETRY_METHODS = frozenset({"GET", "HEAD", "PUT", "DELETE"})
_API = "/api/v1/"
_PARTIAL_CONTENT = 206
_RANGE_NOT_SATISFIABLE = 416
# A server that asks for a longer pause gets the next attempt after this time.
_LONGEST_PAUSE_S = 60.0
# A connection that takes no byte for this time is lost.
_WRITE_STALL_S = 60.0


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


def retry_after(response: httpx.Response) -> float:
    """Return the pause in seconds that the server asks for, up to a minute, or 0."""
    value = response.headers.get("Retry-After", "").strip()
    if value.isdecimal():
        return min(float(value), _LONGEST_PAUSE_S)
    try:
        date = parsedate_to_datetime(value)
    except ValueError:
        return 0.0
    if date.tzinfo is None:
        date = date.replace(tzinfo=UTC)
    pause = (date - datetime.now(UTC)).total_seconds()
    return min(max(0.0, pause), _LONGEST_PAUSE_S)


def segment(value: object) -> str:
    """Return VALUE quoted as one URL path segment."""
    return quote(str(value), safe="")


def request_body[M: BaseModel](model: type[M], value: M | Mapping[str, Any]) -> M:
    """Return VALUE as MODEL. A mapping must pass the model checks."""
    return value if isinstance(value, model) else model.model_validate(value)


def json_object(data: object, *, product_name: str = "API") -> dict[str, Any]:
    """Return a JSON object answer."""
    if not isinstance(data, dict):
        msg = f"{product_name} sent {type(data).__name__}, expected a JSON object."
        raise TypeError(msg)
    return cast("dict[str, Any]", data)


@functools.lru_cache(maxsize=256)
def _adapter(kind: Any) -> TypeAdapter[Any]:
    """Return a cached Pydantic type adapter for KIND."""
    from pydantic import TypeAdapter

    return TypeAdapter[Any](kind)


def answer(kind: Any, data: object) -> Any:
    """Return DATA as KIND, for example `list[SomeModel]`."""
    try:
        adapter = _adapter(kind)
    except TypeError:
        # Annotated metadata may be unhashable.
        from pydantic import TypeAdapter

        adapter = TypeAdapter[Any](kind)
    return adapter.validate_python(data)


def as_json(value: object) -> Any:
    """Return response models as JSON-ready data with the field names of the API."""
    from pydantic import BaseModel

    if isinstance(value, BaseModel):
        return value.model_dump(mode="json", by_alias=True)
    if isinstance(value, list):
        return [as_json(item) for item in cast("list[object]", value)]
    return value


def _download_headers(size: int, etag: str) -> dict[str, str]:
    """Ask for unencoded bytes and resume against the original ETag."""
    headers = {"Accept": "*/*", "Accept-Encoding": "identity"}
    if size:
        headers["Range"] = f"bytes={size}-"
        if etag.startswith('"'):
            headers["If-Range"] = etag
    return headers


def _range_total(response: httpx.Response, start: int) -> int | None:
    """Accept only a requested suffix that reaches the end of the file."""
    match = re.fullmatch(
        rf"bytes {start}-([0-9]+)/([0-9]+)",
        response.headers.get("Content-Range", ""),
    )
    if not start or not match or int(match[1]) + 1 != int(match[2]):
        return None
    return int(match[2])


class Transport(ABC):
    """One HTTP connection pool with the access of one workspace."""

    product_name: ClassVar[str] = "API"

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
        times. The pause is at least the `Retry-After` of the answer, up to one
        minute.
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
        auth: Any = importlib.import_module(".auth", __package__)
        product: Any = importlib.import_module(".product", __package__).PRODUCT
        url: str = auth.api_origin()
        token = os.environ.get(product.variable("API_TOKEN"), "").strip()
        if token:
            return cls(url, token, **options)
        login: httpx.Auth | None = auth.stored_login(url)
        if login is None:
            msg = f"Not signed in to {url}. Run `{product.command} login`."
            raise auth.LoginError(msg)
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
        content: bytes | Iterable[bytes] | None = None,
        replayable: bool = False,
        headers: Mapping[str, str] | None = None,
        ok_status: frozenset[int] = frozenset(),
        timeout_s: float | None = None,
    ) -> httpx.Response:
        """Send one request and return a success answer or an OK_STATUS answer."""

        def send() -> httpx.Response:
            return self._http.request(
                method,
                path,
                params=params,
                json=json_body,
                content=content,
                extensions={"opendle.replayable": replayable},
                headers=headers,
                timeout=(
                    httpx.USE_CLIENT_DEFAULT
                    if timeout_s is None
                    else httpx.Timeout(
                        timeout_s, connect=10.0, write=min(timeout_s, _WRITE_STALL_S)
                    )
                ),
            )

        return self._attempts(method, path, send, retry=retry, ok_status=ok_status)

    def _backoff(self, attempt: int, longest_s: float = _LONGEST_PAUSE_S) -> float:
        """Spread concurrent retries over the second half of each interval."""
        ceiling = min(self.backoff_s * 2**attempt, longest_s)
        return random.uniform(ceiling / 2, ceiling)

    def _attempts(
        self,
        method: str,
        path: str,
        send: Callable[[], httpx.Response],
        *,
        retry: bool,
        ok_status: frozenset[int] = frozenset(),
    ) -> httpx.Response:
        """Call SEND until it has an answer to return, or raise the error."""
        if not path.startswith(_API) or "\\" in path:
            msg = f"{self.product_name} requests must use a relative API path."
            raise ValueError(msg)
        attempt = 0
        while True:
            last = not retry or attempt >= self.retries
            pause = self._backoff(attempt)
            try:
                response = send()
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
                pause = max(pause, retry_after(response))
            self._sleep(pause)
            attempt += 1

    def download_file(
        self,
        path: str,
        target: Path,
        *,
        expected_sha256: str | None = None,
        timeout_s: float = 300.0,
    ) -> tuple[int, str]:
        """Download the file of an API path to TARGET. Return its size and SHA-256.

        The content goes in blocks to `<name>.part` next to TARGET, which
        replaces TARGET when it is complete. A dropped connection resumes at the
        last written byte if the server supports ranges. A failed download
        leaves TARGET unchanged.
        TIMEOUT_S limits the wait for the next bytes, not the whole download.

        Raises:
            ApiError: When the server refuses the file or does not send it.
            ValueError: When the content does not have EXPECTED_SHA256.

        """
        part = target.with_name(f"{target.name}.part")
        size, digest = 0, hashlib.sha256()
        etag = ""

        def send() -> httpx.Response:
            nonlocal size, digest, etag
            with self._http.stream(
                "GET",
                path,
                headers=_download_headers(size, etag),
                timeout=httpx.Timeout(timeout_s, connect=10.0),
            ) as response:
                if size and response.status_code == _RANGE_NOT_SATISFIABLE:
                    size, digest = 0, hashlib.sha256()
                    msg = "Range refused, restarting the download."
                    raise httpx.RemoteProtocolError(msg)
                if not response.is_success:
                    response.read()
                    return response
                total = None
                if response.status_code == _PARTIAL_CONTENT:
                    total = _range_total(response, size)
                    if total is None:
                        size, digest = 0, hashlib.sha256()
                        msg = "Invalid Content-Range, restarting the download."
                        raise httpx.RemoteProtocolError(msg)
                else:
                    size, digest = 0, hashlib.sha256()
                    etag = response.headers.get("ETag", "")
                with part.open("ab" if size else "wb") as file:
                    for block in response.iter_bytes():
                        file.write(block)
                        digest.update(block)
                        size += len(block)
                if total is not None and size != total:
                    size, digest = 0, hashlib.sha256()
                    msg = "Incomplete range, restarting the download."
                    raise httpx.RemoteProtocolError(msg)
                return response

        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._attempts("GET", path, send, retry=True)
            sha256 = digest.hexdigest()
            if expected_sha256 is not None and sha256 != expected_sha256.lower():
                msg = f"{path} has the SHA-256 {sha256}, expected {expected_sha256}."
                raise ValueError(msg)
            part.replace(target)
        finally:
            part.unlink(missing_ok=True)
        return size, sha256

    def _call_raw(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        body: BaseModel | None = None,
    ) -> httpx.Response:
        """Send one API request and return the raw HTTP response."""
        payload = (
            None
            if body is None
            else body.model_dump(mode="json", by_alias=True, exclude_unset=True)
        )
        retry = method in _RETRY_METHODS or bool(
            payload and (payload.get("idempotency_key") or payload.get("client_ref"))
        )
        query = {k: v for k, v in (params or {}).items() if v is not None}
        return self._send(
            method, path, retry=retry, params=query or None, json_body=payload
        )

    def _call(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        body: BaseModel | None = None,
    ) -> Any:
        """Send one API request and return the decoded JSON answer, or None."""
        response = self._call_raw(method, path, params=params, body=body)
        return response.json() if response.content else None

    def _call_model[M: BaseModel](
        self,
        model: type[M],
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        body: BaseModel | None = None,
    ) -> M:
        """Send one API request and validate the raw JSON bytes into MODEL."""
        response = self._call_raw(method, path, params=params, body=body)
        return model.model_validate_json(response.content)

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
