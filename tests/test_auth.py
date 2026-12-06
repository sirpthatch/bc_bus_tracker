import base64

import pytest
from fastapi.testclient import TestClient

from app import config, main


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(config, "SITE_PASSWORD", "pw")
    # No context manager: skip the lifespan so the tracker doesn't start polling.
    return TestClient(main.app)


def test_page_requires_auth(client):
    r = client.get("/")
    assert r.status_code == 401
    assert "WWW-Authenticate" in r.headers


def test_page_with_auth(client):
    token = base64.b64encode(f"{config.SITE_USER}:pw".encode()).decode()
    assert client.get("/", headers={"Authorization": f"Basic {token}"}).status_code == 200


@pytest.mark.parametrize("path", ["/favicon.ico", "/apple-touch-icon.png", "/apple-touch-icon-precomposed.png",
                                  "/apple-touch-icon-120x120.png", "/robots.txt"])
def test_browser_icon_requests_do_not_challenge(client, path):
    r = client.get(path)
    assert r.status_code == 404
    assert "WWW-Authenticate" not in r.headers


def test_api_still_protected(client):
    assert client.get("/api/status").status_code == 401


def test_static_files_revalidate(client):
    token = base64.b64encode(f"{config.SITE_USER}:pw".encode()).decode()
    r = client.get("/charts.js", headers={"Authorization": f"Basic {token}"})
    assert r.status_code == 200
    assert r.headers["Cache-Control"] == "no-cache"
