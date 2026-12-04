"""Tests for JWT authentication, trip ownership isolation, and BYOK quota bypass."""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import httpx

from app.main import _init_auth_tables, app


async def _setup_test_app(tmp_path: Path):
    db_path = tmp_path / "test_auth.db"
    await _init_auth_tables(db_path)
    app.state.sqlite_path = db_path
    mock_graph = MagicMock()
    snapshot = MagicMock()
    snapshot.values = {"user_prompt": "Rome"}
    snapshot.next = ()
    snapshot.tasks = ()
    mock_graph.aget_state = AsyncMock(return_value=snapshot)

    async def empty_stream(*_args, **_kwargs):
        if False:
            yield {}

    mock_graph.astream = empty_stream
    app.state.graph = mock_graph
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def test_register_login_and_thread_isolation(tmp_path: Path):
    async with await _setup_test_app(tmp_path) as client:
        r_a = await client.post(
            "/api/auth/register",
            json={"email": "alice@example.com", "username": "alice", "password": "secret123"},
        )
        assert r_a.status_code == 200
        token_a = r_a.json()["access_token"]

        r_b = await client.post(
            "/api/auth/register",
            json={"email": "bob@example.com", "username": "bob", "password": "secret123"},
        )
        assert r_b.status_code == 200
        token_b = r_b.json()["access_token"]

        me_a = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token_a}"})
        assert me_a.status_code == 200
        assert me_a.json()["email"] == "alice@example.com"

        start_res = await client.post(
            "/api/trips/start",
            headers={"Authorization": f"Bearer {token_a}"},
            json={
                "thread_id": "thread-alice-1",
                "prompt": "5 days in Rome",
                "preferences": {
                    "origin": "London",
                    "destinations": ["Rome"],
                    "start_date": "2027-05-01",
                    "end_date": "2027-05-06",
                    "travelers_count": 2,
                    "budget_amount": 1500,
                },
            },
        )
        assert start_res.status_code == 200

        list_a = await client.get("/api/trips", headers={"Authorization": f"Bearer {token_a}"})
        assert len(list_a.json()) == 1
        list_b = await client.get("/api/trips", headers={"Authorization": f"Bearer {token_b}"})
        assert list_b.json() == []

        forbidden = await client.get(
            "/api/trips/thread-alice-1",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert forbidden.status_code == 403


async def test_quota_enforced_and_byok_bypasses(tmp_path: Path, monkeypatch):
    from app.config import Settings

    monkeypatch.setattr("app.main.get_settings", lambda: Settings(daily_new_trip_limit=2))
    async with await _setup_test_app(tmp_path) as client:
        reg = await client.post(
            "/api/auth/register",
            json={"email": "quota@example.com", "username": "quota", "password": "secret123"},
        )
        token = reg.json()["access_token"]

        for i in range(2):
            res = await client.post(
                "/api/trips/start",
                headers={"Authorization": f"Bearer {token}"},
                json={"thread_id": f"q-{i}", "prompt": "Rome"},
            )
            assert res.status_code == 200

        blocked = await client.post(
            "/api/trips/start",
            headers={"Authorization": f"Bearer {token}"},
            json={"thread_id": "q-over", "prompt": "Rome"},
        )
        assert blocked.status_code == 429

        bypassed = await client.post(
            "/api/trips/start",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Gemini-Key": "user-provided-key",
            },
            json={"thread_id": "q-byok", "prompt": "Rome"},
        )
        assert bypassed.status_code == 200
