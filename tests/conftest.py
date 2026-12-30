"""Keep each test away from the credentials and the network of the machine."""

import pytest


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path_factory):
    monkeypatch.setenv("POPSTER_CONFIG_DIR", str(tmp_path_factory.mktemp("config")))
    monkeypatch.setenv("POPSTER_NO_UPDATE", "1")
    monkeypatch.delenv("POPSTER_API_URL", raising=False)
    monkeypatch.delenv("POPSTER_API_TOKEN", raising=False)
