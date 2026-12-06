"""FastAPI route tests — shape checks only, no subprocess rendering."""
from __future__ import annotations

import pytest

# httpx is required by FastAPI TestClient — in [dev] extra
try:
    from fastapi.testclient import TestClient
    from web.app import app
    WEB_AVAILABLE = True
except ImportError:
    WEB_AVAILABLE = False

pytestmark = pytest.mark.skipif(not WEB_AVAILABLE, reason="fastapi/httpx not installed")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_channels_returns_list(client) -> None:
    r = client.get("/api/channels")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list)
    assert len(body) >= 1
    ch = body[0]
    for key in ("name", "niche", "episode_count", "done_count", "svg_count"):
        assert key in ch, f"missing key {key!r} in channel response"


def test_episodes_returns_list(client) -> None:
    r = client.get("/api/channels/gita/episodes")
    assert r.status_code == 200
    episodes = r.json()
    assert isinstance(episodes, list)
    assert len(episodes) >= 1
    ep = episodes[0]
    for key in ("id", "has_authored", "has_recipe", "has_voice", "done"):
        assert key in ep, f"missing key {key!r} in episode response"


def test_svgs_returns_list(client) -> None:
    r = client.get("/api/channels/gita/svgs")
    assert r.status_code == 200
    svgs = r.json()
    assert isinstance(svgs, list)


def test_new_refuses_existing_episode(client) -> None:
    # bg-01-01 already exists on disk — API must reject with 400
    r = client.post("/api/new", json={"episode_id": "bg-01-01"})
    assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text}"
    assert "refusing to overwrite" in r.text.lower() or "already exists" in r.text.lower()


def test_new_rejects_empty_id(client) -> None:
    # run.sh prints "usage" and exits 2 for empty id — FastAPI should surface 400
    r = client.post("/api/new", json={"episode_id": ""})
    # either validation error (422) or the shell's non-zero exit (400) — not 200
    assert r.status_code in (400, 422), f"unexpected status {r.status_code}"
