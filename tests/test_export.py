"""Exercise `popster export` with synthetic data and an in-memory transport."""

import hashlib
import json

import httpx
import pytest

from popster_sdk import PopsterClient
from popster_sdk.cli import run

ORIGIN = "https://popster.example.org"
API = "/api/v1"
AVATAR = b"a picture"
CLIP = b"a video of the bakery"
SECOND = b"another video"
DATA_FILES = {
    "analytics",
    "channels",
    "inbox",
    "library",
    "media",
    "members",
    "publications",
    "webhooks",
    "workspace",
}


def media(media_id, content, *, name="clip.mp4", available=True):
    return {
        "id": media_id,
        "sha256": hashlib.sha256(content).hexdigest(),
        "filename": name,
        "type": "video",
        "content_type": "video/mp4",
        "size_bytes": len(content),
        "duration": 2.5,
        "width": 1,
        "height": 1,
        "created_at": "2026-01-01T00:00:00Z",
        "original_available": available,
        "original_deleted_at": None if available else "2026-02-01T00:00:00Z",
        "download_path": f"{API}/media/{media_id}/content" if available else None,
        "optional": True,
    }


def snapshot():
    return {
        "schema_version": 1,
        "exported_at": "2027-01-02T03:04:05Z",
        "workspace": {
            "id": "ws1",
            "name": "Bakery",
            "created_at": "2026-01-01T00:00:00Z",
            "time_zone": "Europe/Paris",
            "main_language": "en",
            "spoken_languages": ["fr"],
            "reply_prompt": None,
            "manual_task_lead_minutes": 0,
            "media_retention_days": 30,
            "avatar": {
                "content_type": "image/png",
                "sha256": hashlib.sha256(AVATAR).hexdigest(),
                "download_path": f"{API}/workspaces/ws1/avatar",
            },
        },
        "members": [{"id": "user-1", "email": "ada@example.org"}],
        "invitations": [{"id": "invite-1"}],
        "channels": [{"id": "ch1"}],
        "tags": [{"id": "tag-1", "name": "bread"}],
        "templates": [{"id": "template-1"}],
        "saved_replies": [{"id": "reply-1"}],
        "publications": [{"id": "p1", "text": "Pain frais à sept heures"}],
        "inbox": [{"id": "item-1"}],
        "analytics": {"metric_snapshots": [], "credit_usage": [{"credits": 7}]},
        "webhooks": {"post_webhooks": [], "post_webhook_deliveries": []},
        # Two files with one name, and one that the retention deleted.
        "media": [
            media("m1", CLIP),
            media("m2", SECOND, name="../clip.mp4"),
            media("m3", b"old", available=False),
        ],
        "excluded": ["Credentials of the channels."],
        "notes": ["Media can end."],
    }


class Service:
    """The part of the API that the export uses."""

    def __init__(self):
        self.export = snapshot()
        self.files = {
            f"{API}/media/m1/content": CLIP,
            f"{API}/media/m2/content": SECOND,
            f"{API}/workspaces/ws1/avatar": AVATAR,
        }
        self.failures = {}
        self.downloads = []

    def __call__(self, request):
        assert request.method == "GET"
        assert request.headers["authorization"] == "Bearer fictional"
        path = request.url.path
        if path in self.failures:
            status, detail = self.failures[path]
            return httpx.Response(status, json={"detail": detail})
        if path == f"{API}/workspace/export":
            return httpx.Response(200, json=self.export)
        self.downloads.append(path)
        return httpx.Response(200, content=self.files[path])


@pytest.fixture
def service(monkeypatch):
    fake = Service()
    monkeypatch.setattr(
        PopsterClient,
        "from_env",
        classmethod(
            lambda cls: cls(ORIGIN, "fictional", transport=httpx.MockTransport(fake))
        ),
    )
    return fake


def export(folder, capsys, *options):
    code = run(["export", str(folder), "--quiet", *options])
    captured = capsys.readouterr()
    return code, json.loads(captured.out) if captured.out else captured.err


def read(folder, name):
    return json.loads((folder / name).read_text("utf-8"))


def test_a_full_export_has_the_data_the_media_and_the_picture(
    service, tmp_path, capsys
):
    folder = tmp_path / "copy"
    code, summary = export(folder, capsys)
    assert code == 0
    assert summary["complete"] is True
    assert summary["media_summary"] == {"total": 3, "downloaded": 3}

    assert {path.stem for path in (folder / "data").iterdir()} == DATA_FILES
    assert (folder / "media/m1-clip.mp4").read_bytes() == CLIP
    assert (folder / "media/m2--clip.mp4").read_bytes() == SECOND
    assert {path.name for path in (folder / "media").iterdir()} == {
        "m1-clip.mp4",
        "m2--clip.mp4",
    }
    assert (folder / "workspace/avatar.png").read_bytes() == AVATAR

    workspace = read(folder, "data/workspace.json")
    assert workspace["schema_version"] == 1
    assert workspace["workspace"]["name"] == "Bakery"
    members = read(folder, "data/members.json")
    assert members["members"][0]["email"] == "ada@example.org"
    assert [item["id"] for item in members["invitations"]] == ["invite-1"]
    library = read(folder, "data/library.json")
    assert set(library) == {"tags", "templates", "saved_replies"}
    assert read(folder, "data/publications.json") == service.export["publications"]
    assert read(folder, "data/analytics.json")["credit_usage"] == [{"credits": 7}]
    # The deleted original keeps its metadata.
    assert [
        (item["id"], item["original_available"])
        for item in read(folder, "data/media.json")
    ] == [("m1", True), ("m2", True), ("m3", False)]

    manifest = read(folder, "manifest.json")
    assert manifest["workspace_id"] == "ws1"
    assert {item["id"] for item in manifest["media"]} == {
        "m1",
        "m2",
        "workspace-avatar",
    }
    readme = (folder / "README.txt").read_text("utf-8")
    assert "Credentials of the channels." in readme
    assert "Media can end." in readme


def test_the_default_folder_names_the_workspace_and_the_day(
    service, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    assert run(["export", "--no-media", "--quiet"]) == 0
    capsys.readouterr()
    assert (tmp_path / "popster-export-bakery-2027-01-02/manifest.json").is_file()


def test_an_export_without_media_downloads_nothing(service, tmp_path, capsys):
    folder = tmp_path / "copy"
    code, summary = export(folder, capsys, "--no-media")
    assert (code, summary["include_media"], service.downloads) == (0, False, [])
    assert summary["media_summary"] == {"total": 3, "not_requested": 3}
    assert not (folder / "media").exists()


def test_the_same_command_continues_an_export(service, tmp_path, capsys):
    folder = tmp_path / "copy"
    failed = f"{API}/media/m2/content"
    service.failures[failed] = (500, "Try again.")
    code, summary = export(folder, capsys)
    assert (code, summary["complete"]) == (1, False)
    assert len(summary["failed"]) == 1

    service.failures.clear()
    service.downloads.clear()
    code, summary = export(folder, capsys)
    assert (code, summary["complete"]) == (0, True)
    assert service.downloads == [failed]
    assert summary["media_summary"] == {"total": 3, "downloaded": 1, "skipped": 2}


def test_a_file_that_the_retention_deleted_does_not_fail_the_export(
    service, tmp_path, capsys
):
    service.failures[f"{API}/media/m1/content"] = (410, "The original was deleted.")
    code, summary = export(tmp_path / "copy", capsys)
    assert (code, summary["complete"]) == (0, True)
    assert summary["media_summary"]["missing"] == 1
    assert any("media/m1-clip.mp4" in text for text in summary["warnings"])


def test_a_member_who_is_not_an_admin_gets_the_reason(service, tmp_path, capsys):
    service.failures[f"{API}/workspace/export"] = (403, "This needs the role admin.")
    folder = tmp_path / "copy"
    code, error = export(folder, capsys)
    assert code == 1
    assert "Only an admin of the workspace" in error
    assert "popster login" in error
    assert not folder.exists()


def test_an_incomplete_answer_writes_no_export(service, tmp_path, capsys):
    del service.export["inbox"]
    folder = tmp_path / "copy"
    code, error = export(folder, capsys)
    assert code == 1
    assert "inbox" in error
    assert not folder.exists()


def test_the_data_files_have_the_values_of_the_server(service, tmp_path, capsys):
    service.export["inbox"] = [{"text": "Été 🥖", "at": "2026-01-01T00:00:00+02:00"}]
    service.export["media"][0]["new_field"] = {"later": 1}
    folder = tmp_path / "copy"
    assert export(folder, capsys)[0] == 0
    for name in ("inbox", "media", "analytics", "webhooks"):
        assert read(folder, f"data/{name}.json") == service.export[name]
