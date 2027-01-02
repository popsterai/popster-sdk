"""Exercise the package with synthetic data and an in-memory transport."""

import json
import os
import re
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from popster_sdk import PopsterClient, PopsterError, auth, install
from popster_sdk.cli import _parser, run

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://popster.example.org"
CHANNEL = {
    "id": "ch1",
    "network": "bluesky",
    "connection_label": "Bluesky",
    "name": "Bakery",
    "account_name": "Bakery",
    "handle": "@bakery.example",
    "avatar_url": None,
    "tags": [],
    "publish_enabled": True,
    "community_enabled": True,
    "messages_enabled": False,
    "messages_error": None,
    "inbox_synced_at": None,
    "messages_synced_at": None,
    "metrics_read_at": None,
    "analytics_enabled": True,
    "status": "ok",
    "inbox_error": None,
    "settings": {},
    "capabilities": {"text_limit": 300},
    "options_schema": {},
}
ACCESS = {
    "user_id": "user-1",
    "user": "Ada Example",
    "client": "Test agent",
    "role": "writer",
    "publish_mode": "review",
    "workspace": {
        "id": "ws1",
        "name": "Bakery",
        "time_zone": "Europe/Paris",
        "main_language": "en",
        "spoken_languages": ["en", "fr"],
    },
}

COUNTS = (
    "total",
    "scheduled",
    "sending",
    "transferred",
    "published",
    "failed",
    "cancelled",
    "deleted",
    "imported",
)


def media(name, kind="image"):
    return {
        "id": "m1",
        "name": name,
        "type": kind,
        "content_type": "image/jpeg",
        "size": 10,
        "duration": None,
        "width": 1,
        "height": 1,
        "sha256": "0" * 64,
        "url": "/api/v1/media/m1/file",
        "available": True,
        "thumbnail_url": None,
        "created_at": "2026-01-01T00:00:00Z",
        "last_used_at": None,
        "next_scheduled_at": None,
        "networks": [],
        "planned_networks": [],
        "titles": [],
    }


def publication(body):
    return {
        "id": "p1",
        "client_ref": body.get("client_ref"),
        "related": None,
        "related_publication_id": None,
        "stage": body["stage"],
        "origin": "popster",
        "author": {"kind": "agent", "name": "Test agent", "user_id": None},
        "review": None,
        "submitted_at": None,
        "released_at": None,
        "kind": body["kind"],
        "title": "",
        "text": body.get("text", ""),
        "options": {},
        "media": [],
        "attachments": [],
        "comments": [],
        "like": False,
        "thread": [],
        "tags": [],
        "scheduled_at": body.get("scheduled_at"),
        "preview_url": None,
        "repeat_series_id": None,
        "replaceable": True,
        "summary": dict.fromkeys(COUNTS, 0),
        "revision": "r1",
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-01-01T00:00:00Z",
        "deliveries": [],
    }


class Service:
    """The part of the API that the commands use."""

    def __init__(self):
        self.created = []
        self.checked = []
        self.uploads = []
        self.parts = []
        self.queries = []
        self.reports = []
        self.problems = []
        self.uploaded = 0
        self.lose_part = False
        self.existing_post = None

    def __call__(self, request):
        assert request.url.host == "popster.example.org"
        assert request.headers["authorization"] == "Bearer fictional"
        path = request.url.path.removeprefix("/api/v1")
        self.queries.append((path, dict(request.url.params)))
        body = (
            json.loads(request.content)
            if request.method == "POST" and request.content
            else None
        )
        match request.method, path:
            case "GET", "/access":
                return httpx.Response(200, json=ACCESS)
            case "GET", "/channels":
                return httpx.Response(200, json=[CHANNEL])
            case "POST", "/media/uploads":
                self.uploads.append(body)
                self.name = body["name"]
                self.uploaded = 0
                return httpx.Response(
                    201,
                    json={
                        # The public address can differ from the address in use.
                        "upload_url": "https://cdn.example.org/api/v1/media/uploads/s",
                        "expires_at": "2030-01-01T00:00:00Z",
                        "max_bytes": 100,
                        "part_bytes": 4,
                    },
                )
            case "PUT", "/media/uploads/s":
                return self.part(request)
            case "POST", "/publications/check":
                self.checked.append(body)
                return httpx.Response(200, json={"problems": self.problems})
            case "POST", "/publications":
                if self.existing_post:
                    return httpx.Response(
                        200, json={"publication": self.existing_post, "created": False}
                    )
                self.created.append(body)
                return httpx.Response(
                    201, json={"publication": publication(body), "created": True}
                )
            case "GET", "/publications":
                return httpx.Response(200, json={"items": [], "next_cursor": None})
            case "GET", "/inbox":
                return httpx.Response(200, json=[])
            case "GET", "/reports":
                return httpx.Response(
                    200,
                    json={"agent_policy": "ask", "ai_enabled": False, "reports": []},
                )
            case "POST", "/reports":
                self.reports.append(body)
                return httpx.Response(200, json={"id": "r1"})
        return httpx.Response(
            404,
            json={
                "status": 404,
                "message": "Not found.",
                "problems": [
                    {
                        "channel": None,
                        "field": "id",
                        "code": "not_found",
                        "message": "Not found.",
                    }
                ],
            },
        )

    def part(self, request):
        span = request.headers["content-range"]
        self.parts.append(span)
        if self.lose_part:
            self.lose_part = False
            return httpx.Response(503)
        if not span.startswith("bytes */"):
            self.uploaded += len(request.content)
        total = int(span.rpartition("/")[2])
        if self.uploaded < total:
            return httpx.Response(202, json={"received": self.uploaded, "total": total})
        return httpx.Response(200, json=media(self.name))


@pytest.fixture
def service(monkeypatch):
    server = Service()
    monkeypatch.setattr(
        PopsterClient,
        "from_env",
        lambda: PopsterClient(
            ORIGIN,
            "fictional",
            transport=httpx.MockTransport(server),
            sleep=lambda _: None,
        ),
    )
    return server


def output(capsys):
    return json.loads(capsys.readouterr().out)


def test_the_contract_the_methods_and_the_skills_agree():
    spec = json.loads((ROOT / "openapi.json").read_text())
    generated = set()
    for path, methods in spec["paths"].items():
        assert not re.search(
            r"/(admin|auth|tokens|members|onboarding|webhooks)\b", path
        )
        for operation in methods.values():
            if tool := operation.get("x-mcp"):
                assert callable(getattr(PopsterClient, tool["name"]))
                generated.add("popster_" + tool["name"])
    for name in re.findall(
        r'"\$ref": "#/components/schemas/([^"]+)"', json.dumps(spec)
    ):
        assert name in spec["components"]["schemas"]
    skills = list(install.SKILLS.glob("*/SKILL.md"))
    assert len(skills) == 5
    commands = set(_parser()._subparsers._group_actions[0].choices)
    for skill in skills:
        text = skill.read_text()
        # Only the MCP server has these forms of an upload and of a new post.
        assert set(re.findall(r"\bpopster_\w+", text)) <= generated | {
            "popster_upload_media",
            "popster_draft_publication",
        }
        assert set(
            re.findall(r"^popster (\w+)|`popster (\w+)", text, re.MULTILINE)
        ) <= {pair for name in commands for pair in ((name, ""), ("", name))}
        for name in re.findall(r"`(popster-\w+)`", text):
            assert (install.SKILLS / name / "SKILL.md").is_file()


def test_whoami_and_channels(service, capsys):
    assert run(["whoami"]) == 0
    assert output(capsys) == ACCESS
    assert run(["channels"]) == 0
    assert "options_schema" not in output(capsys)[0]
    assert run(["channels", "ch1"]) == 0
    assert output(capsys)["capabilities"] == {"text_limit": 300}
    assert run(["channels", "other"]) == 1
    assert "No channel other" in capsys.readouterr().err


def test_a_large_file_continues_after_a_lost_part(service, tmp_path, capsys):
    file = tmp_path / "bread.jpg"
    file.write_bytes(b"0123456789")
    service.lose_part = True
    assert run(["media", "upload", str(file)]) == 0
    assert output(capsys)["id"] == "m1"
    assert service.parts == [
        "bytes 0-3/10",
        "bytes */10",
        "bytes 0-3/10",
        "bytes 4-7/10",
        "bytes 8-9/10",
    ]
    file.write_bytes(b"")
    assert run(["media", "upload", str(file)]) == 1
    file.write_bytes(b"0" * 101)
    assert run(["media", "upload", str(file)]) == 1
    assert "The limit is 100" in capsys.readouterr().err


def test_an_oversize_file_does_not_reserve_a_ticket(service, tmp_path, capsys):
    file = tmp_path / "large.mp4"
    with file.open("wb") as handle:
        handle.truncate(2 * 1024**3 + 1)
    assert run(["media", "upload", str(file)]) == 1
    assert "The limit is" in capsys.readouterr().err
    assert service.queries == []


def test_upload_media_defaults_are_backward_compatible(service, tmp_path):
    photo = tmp_path / "bread.jpg"
    photo.write_bytes(b"0123")
    unknown = tmp_path / "abc123"
    unknown.write_bytes(b"0123")
    with PopsterClient.from_env() as client:
        assert client.upload_media(photo).name == "bread.jpg"
        assert client.upload_media(unknown).name == "abc123"
    assert service.uploads == [
        {"name": "bread.jpg", "content_type": "image/jpeg"},
        {"name": "abc123", "content_type": None},
    ]


def test_upload_media_accepts_explicit_name_and_duration(service, tmp_path):
    file = tmp_path / "9f86d081884c7d65"
    file.write_bytes(b"0123")
    with PopsterClient.from_env() as client:
        stored = client.upload_media(
            file,
            name="master.mp4",
            content_type="video/mp4",
            duration=12.5,
        )
        zero = client.upload_media(file, name="still.mp4", duration=0.0)
    assert stored.name == "master.mp4"
    assert zero.name == "still.mp4"
    assert service.uploads == [
        {"name": "master.mp4", "content_type": "video/mp4", "duration": 12.5},
        {"name": "still.mp4", "content_type": "video/mp4", "duration": 0.0},
    ]


def test_upload_media_guesses_content_type_from_explicit_name(service, tmp_path):
    file = tmp_path / "abc123"
    file.write_bytes(b"0123")
    with PopsterClient.from_env() as client:
        stored = client.upload_media(file, name="clip.mp4")
    assert stored.name == "clip.mp4"
    assert service.uploads == [{"name": "clip.mp4", "content_type": "video/mp4"}]


def test_upload_media_validates_explicit_name_and_duration(service, tmp_path):
    file = tmp_path / "abc123"
    file.write_bytes(b"0123")
    with PopsterClient.from_env() as client:
        with pytest.raises(ValidationError):
            client.upload_media(file, name="")
        with pytest.raises(ValidationError):
            client.upload_media(file, name="clip.mp4", duration=-1.0)
    assert service.queries == []


def test_a_lost_final_answer_recovers_the_media_without_reupload(service, tmp_path):
    file = tmp_path / "bread.jpg"
    file.write_bytes(b"0123456789")
    reads = 0

    def handle(request):
        nonlocal reads
        if request.url.path == "/api/v1/media/m1":
            reads += 1
            assert request.headers["authorization"] == "Bearer fictional"
            if reads == 1:
                return httpx.Response(404)
            return httpx.Response(200, json=media(file.name))
        response = service(request)
        if request.method == "POST":
            return httpx.Response(201, json={**response.json(), "media_id": "m1"})
        if request.headers["content-range"] == "bytes 8-9/10":
            raise httpx.ReadError("connection lost")
        if request.headers["content-range"] == "bytes */10":
            return httpx.Response(404)
        return response

    with PopsterClient(
        ORIGIN, "fictional", transport=httpx.MockTransport(handle), sleep=lambda _: None
    ) as client:
        assert client.upload_media(file).id == "m1"
    assert service.uploaded == 10
    assert service.parts == [
        "bytes 0-3/10",
        "bytes 4-7/10",
        "bytes 8-9/10",
        "bytes */10",
    ]


class Parts:
    """Keep the parts of two upload URLs, and fail as the test says."""

    def __init__(self, size):
        self.size = size
        self.content = b""
        self.tickets = 0
        self.probes = 0
        self.open = False
        self.down = False
        self.stored = False
        self.lookups = 0
        self.refused = ""

    def __call__(self, request):
        path = request.url.path.removeprefix("/api/v1")
        if self.down:
            raise httpx.ConnectError("no route")
        match request.method, path:
            case "GET", "/access":
                return httpx.Response(200, json=ACCESS)
            case "GET", "/media/m1":
                self.lookups += 1
                if not self.stored:
                    return httpx.Response(404)
                return self.media()
            case "POST", "/media/uploads":
                self.tickets += 1
                self.content = b""
                self.open = True
                return httpx.Response(
                    201,
                    json={
                        "upload_url": f"{ORIGIN}/api/v1/media/uploads/s{self.tickets}",
                        "media_id": "m1",
                        "expires_at": "2030-01-01T00:00:00Z",
                        "max_bytes": self.size,
                        "part_bytes": 8 << 20,
                    },
                )
        if not self.open or path != f"/media/uploads/s{self.tickets}":
            return httpx.Response(404, json={"detail": "Used or expired."})
        if path == self.refused:
            return httpx.Response(409, json={"detail": "Send the bytes from 0."})
        if request.headers["content-range"].startswith("bytes */"):
            self.probes += 1
        else:
            self.content += request.read()
        if len(self.content) == self.size:
            self.open, self.stored = False, True
            return self.media()
        # The connection is lost after the second part.
        self.down = len(self.content) == 16 << 20 and self.probes == 0
        return httpx.Response(202, json={"received": len(self.content)})

    def media(self):
        return httpx.Response(200, json=media("clip.mp4"))


@pytest.fixture
def parts(tmp_path, monkeypatch):
    """A file of three parts, and a server that is lost after the second."""
    file = tmp_path / "clip.mp4"
    file.write_bytes(os.urandom(20 << 20))
    server = Parts(file.stat().st_size)
    monkeypatch.setattr(
        PopsterClient,
        "from_env",
        lambda: PopsterClient(
            ORIGIN,
            "fictional",
            transport=httpx.MockTransport(server),
            sleep=lambda _: None,
        ),
    )
    return file, server


def records():
    return list((auth.config_dir() / "uploads").glob("*"))


def test_the_same_command_continues_an_upload(parts, capsys):
    file, server = parts
    assert run(["media", "upload", str(file)]) == 1
    told = capsys.readouterr().err
    assert "%: ConnectError: no route. Trying again for up to 300 s." in told
    assert "Upload the same file again within an hour to continue." in told
    assert "/uploads/s1" not in told
    (record,) = records()
    assert record.stat().st_mode & 0o777 == 0o600
    server.down = False
    assert run(["media", "upload", str(file)]) == 0
    assert output(capsys)["id"] == "m1"
    assert server.content == file.read_bytes()
    assert (server.tickets, server.probes) == (1, 1)
    assert records() == []


@pytest.mark.parametrize("change", ["file", "expired", "refused", "old"])
def test_an_upload_that_cannot_continue_starts_again(parts, capsys, change):
    file, server = parts
    assert run(["media", "upload", str(file)]) == 1
    server.down = False
    server.probes = 1
    if change == "file":
        # Also a change that keeps the size and the time of the file.
        before = file.stat()
        file.write_bytes(os.urandom(20 << 20))
        os.utime(file, ns=(before.st_atime_ns, before.st_mtime_ns))
    elif change == "expired":
        server.open = False
    elif change == "refused":
        server.refused = "/media/uploads/s1"
    else:
        (record,) = records()
        os.utime(record, (0, 0))
    capsys.readouterr()
    assert run(["media", "upload", str(file)]) == 0
    assert server.tickets == 2
    assert server.content == file.read_bytes()


def test_a_library_call_keeps_no_record(parts):
    file, _ = parts
    with PopsterClient.from_env() as client, pytest.raises(PopsterError):
        client.upload_media(file)
    assert records() == []


def test_the_answer_to_the_last_part_can_be_late(parts):
    """Wait for the server to store the file, and do not send it again."""
    file, server = parts
    server.probes = 1
    lost = []

    def handle(request):
        late = server.lookups == 8
        answer = server(request)
        if request.method == "PUT" and server.stored and not lost:
            lost.append(request)
            raise httpx.ReadError("reset")
        if request.method == "GET" and not late:
            return httpx.Response(404)
        return answer

    with PopsterClient(
        ORIGIN, "fictional", transport=httpx.MockTransport(handle), sleep=lambda _: None
    ) as client:
        assert client.upload_media(file).id == "m1"
    assert server.tickets == 1


def test_check_reports_the_upload_but_saves_no_post(service, tmp_path, capsys):
    file = tmp_path / "bread.jpg"
    file.write_bytes(b"0123")
    assert run(["post", "--channel", "ch1", "--file", str(file), "--check"]) == 0
    result = output(capsys)
    assert result["saved"] is False
    assert result["uploaded"] == ["m1"]
    assert service.uploaded == 4
    assert not service.created


def test_a_post_goes_to_the_review_queue(service, tmp_path, capsys):
    file = tmp_path / "bread.jpg"
    file.write_bytes(b"0123")
    arguments = ["post", "--channel", "ch1", "--text", "Fresh bread"]
    arguments += ["--file", str(file), "--alt", "Three loaves"]
    arguments += ["--at", "2027-03-05T08:00:00+01:00"]
    assert run(arguments) == 0
    answer = output(capsys)
    assert answer["review"] == ORIGIN + "/posts/review"
    assert answer["created"] is True
    assert answer["stage"] == "review"
    (body,) = service.created
    assert service.checked == [body]
    assert body["stage"] == "review"
    assert body["kind"] == "image"
    assert body["media"] == [{"id": "m1", "alt_text": "Three loaves"}]
    assert body["client_ref"].startswith("sdk-")


def test_a_post_with_a_problem_is_not_saved(service, capsys):
    service.problems = [
        {
            "channel": "ch1",
            "field": "text",
            "code": "text_too_long",
            "message": "The text is too long.",
        }
    ]
    assert run(["post", "--channel", "ch1", "--text", "Long"]) == 1
    assert output(capsys)["problems"][0]["code"] == "text_too_long"
    service.problems = []
    assert run(["post", "--channel", "ch1", "--text", "Short", "--check"]) == 0
    assert output(capsys)["saved"] is False
    assert not service.created


def test_a_reused_reference_returns_the_existing_post(service, tmp_path, capsys):
    request = {"kind": "text", "channels": ["ch1"], "text": "Hi", "client_ref": "one"}
    service.existing_post = publication({**request, "stage": "released"})
    file = tmp_path / "post.json"
    file.write_text(json.dumps({**request, "text": "Changed"}))
    assert run(["post", "--json", str(file)]) == 0
    answer = output(capsys)
    assert answer["created"] is False
    assert answer["saved"] is False
    assert answer["stage"] == "released"
    assert "review" not in answer
    assert not service.created


def test_a_complete_request_never_publishes(service, tmp_path, capsys):
    file = tmp_path / "post.json"
    request = {"kind": "text", "channels": ["ch1"], "text": "Hi", "client_ref": "one"}
    file.write_text(json.dumps(request))
    assert run(["post", "--json", str(file)]) == 0
    assert service.created == [{**request, "stage": "review"}]
    for wrong in ({"stage": "released"}, {"typo": 1}):
        file.write_text(json.dumps({**request, **wrong}))
        assert run(["post", "--json", str(file)]) == 1
    file.write_text("[]")
    assert run(["post", "--json", str(file)]) == 1
    assert run(["post", "--json", str(file), "--text", "Hi"]) == 1
    assert len(service.created) == 1


@pytest.mark.parametrize(
    "arguments",
    [
        ["--text", "No channel"],
        ["--channel", "ch1", "--alt", "No file"],
        ["--channel", "ch1", "--file", "missing.jpg"],
    ],
)
def test_a_wrong_post_sends_nothing(service, arguments):
    assert run(["post", *arguments]) == 1
    assert not service.queries


def test_a_time_needs_its_zone(service):
    with pytest.raises(SystemExit):
        run(["post", "--channel", "ch1", "--at", "2027-03-05T08:00:00"])


def test_posts_and_inbox(service, capsys):
    assert run(["posts", "--stage", "review", "--order", "updated"]) == 0
    assert service.queries[-1] == (
        "/publications",
        {"stage": "review", "order": "updated"},
    )
    assert run(["posts", "--client-ref", "one", "--order", "submitted_asc"]) == 0
    assert service.queries[-1] == (
        "/publications",
        {"client_ref": "one", "order": "submitted_asc"},
    )
    assert run(["inbox", "--kind", "comment"]) == 0
    assert service.queries[-1] == ("/inbox", {"state": "new", "kind": "comment"})
    capsys.readouterr()
    assert run(["posts", "missing"]) == 1
    assert "id: Not found. [not_found]" in capsys.readouterr().err


def test_an_error_has_its_problems(service):
    with PopsterClient.from_env() as client, pytest.raises(PopsterError) as error:
        client.read_conversation("missing")
    assert error.value.status_code == 404
    assert error.value.problems[0].code == "not_found"


def test_a_report_needs_its_preview(service, capsys):
    report = ["report", "--component", "Upload", "--body", "It stops at 70 percent."]
    assert run(report) == 0
    preview = output(capsys)["preview_id"]
    assert not service.reports
    assert run([*report, "--send", "other"]) == 1
    assert run([*report, "--send", preview]) == 0
    assert service.reports[0]["confirmed"] is True


def test_setup_makes_a_folder_and_keeps_the_text_of_the_user(tmp_path):
    root = tmp_path / "posts"
    install.setup(root)
    agents = root / "AGENTS.md"
    assert "popster-feedback" in agents.read_text()
    assert (root / "CLAUDE.md").read_text() == "@AGENTS.md\n"
    assert (root / ".claude/skills/popster/SKILL.md").is_file()
    assert (root / "media").is_dir()
    text = agents.read_text().replace("ask each time", "never")
    agents.write_text("My rule.\n\n" + text)
    install.setup(root)
    assert agents.read_text() == "My rule.\n\n" + text


def test_doctor_names_the_missing_parts(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run(["doctor"]) == 1
    todo = " ".join(json.loads(capsys.readouterr().out)["todo"])
    assert "popster setup" in todo and "popster login" in todo
