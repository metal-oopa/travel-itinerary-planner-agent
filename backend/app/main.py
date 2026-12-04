"""FastAPI server with lifespan checkpointer, JWT auth, and SSE trip streaming."""

from __future__ import annotations

import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

import aiosqlite
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
from pydantic import BaseModel, Field

from app.auth import (
    AuthTokenResponse,
    UserPublic,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.config import get_settings
from app.graph.builder import build_trip_graph
from app.graph.state import TripPreferences


class RegisterRequest(BaseModel):
    email: str
    username: str
    password: str = Field(min_length=6)


class LoginRequest(BaseModel):
    email: str
    password: str


class StartTripRequest(BaseModel):
    thread_id: str | None = None
    prompt: str = ""
    preferences: TripPreferences | None = None


class ResumeTripRequest(BaseModel):
    resume_payload: dict[str, Any]


class MessageTripRequest(BaseModel):
    message: str


async def _init_auth_tables(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                username TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS trip_threads (
                thread_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT 'Untitled Trip',
                destination_summary TEXT NOT NULL DEFAULT '',
                dates_summary TEXT NOT NULL DEFAULT '',
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                action TEXT NOT NULL,
                day TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    sqlite_path = Path(settings.sqlite_path)
    await _init_auth_tables(sqlite_path)
    app.state.sqlite_path = sqlite_path

    if settings.database_url:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        from psycopg.rows import dict_row
        from psycopg_pool import AsyncConnectionPool

        async with AsyncConnectionPool(
            conninfo=settings.database_url,
            min_size=1,
            max_size=10,
            kwargs={"autocommit": True, "row_factory": dict_row, "prepare_threshold": 0},
        ) as pool:
            checkpointer = AsyncPostgresSaver(pool)
            await checkpointer.setup()
            app.state.graph = build_trip_graph(checkpointer=checkpointer)
            yield
    else:
        async with AsyncSqliteSaver.from_conn_string(str(sqlite_path)) as checkpointer:
            app.state.graph = build_trip_graph(checkpointer=checkpointer)
            yield


app = FastAPI(title="VoyageGraph API", version="0.1.0", lifespan=lifespan)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, Any]:
    s = get_settings()
    return {
        "status": "ok",
        "llm_configured": bool(s.gemini_api_key or s.groq_api_key),
        "serpapi_enabled": bool(s.serpapi_api_key),
        "tavily_enabled": bool(s.tavily_api_key),
    }


@app.post("/api/auth/register", response_model=AuthTokenResponse)
async def register(body: RegisterRequest) -> AuthTokenResponse:
    user_id = str(uuid.uuid4())
    pw_hash = hash_password(body.password)
    async with aiosqlite.connect(app.state.sqlite_path) as db:
        cursor = await db.execute("SELECT id FROM users WHERE email = ?", (body.email,))
        if await cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )
        await db.execute(
            "INSERT INTO users (id, email, username, password_hash) VALUES (?, ?, ?, ?)",
            (user_id, body.email, body.username, pw_hash),
        )
        await db.commit()
    user = UserPublic(id=user_id, email=body.email, username=body.username)
    return AuthTokenResponse(access_token=create_access_token(user), user=user)


@app.post("/api/auth/login", response_model=AuthTokenResponse)
async def login(body: LoginRequest) -> AuthTokenResponse:
    async with aiosqlite.connect(app.state.sqlite_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id, email, username, password_hash FROM users WHERE email = ?",
            (body.email,),
        )
        row = await cursor.fetchone()
    if not row or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    user = UserPublic(id=row["id"], email=row["email"], username=row["username"])
    return AuthTokenResponse(access_token=create_access_token(user), user=user)


@app.get("/api/auth/me", response_model=UserPublic)
async def me(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    return current_user


async def _check_and_record_quota(
    user_id: str,
    action: str,
    *,
    byok_gemini: str | None,
) -> None:
    """Enforce daily per-user quota unless user supplies their own Gemini BYOK key."""
    if byok_gemini and byok_gemini.strip():
        return
    s = get_settings()
    limit = s.daily_new_trip_limit if action == "new_trip" else s.daily_refinement_limit
    async with aiosqlite.connect(app.state.sqlite_path) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM usage_logs WHERE user_id = ? AND action = ? AND day = DATE('now')",
            (user_id, action),
        )
        row = await cursor.fetchone()
        count = int(row[0]) if row else 0
        if count >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Daily {action} limit ({limit}) reached. Supply X-Gemini-Key to bypass.",
            )
        await db.execute(
            "INSERT INTO usage_logs (user_id, action, day) VALUES (?, ?, DATE('now'))",
            (user_id, action),
        )
        await db.commit()


async def _verify_thread_owner(thread_id: str, user_id: str) -> None:
    async with aiosqlite.connect(app.state.sqlite_path) as db:
        cursor = await db.execute(
            "SELECT user_id FROM trip_threads WHERE thread_id = ?",
            (thread_id,),
        )
        row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    if row[0] != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")


def _sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


async def _stream_graph_run(
    graph: Any,
    input_data: Any,
    config: dict[str, Any],
) -> AsyncIterator[str]:
    try:
        async for chunk in graph.astream(input_data, config=config, stream_mode="updates"):
            if "__interrupt__" in chunk:
                interrupts = chunk["__interrupt__"]
                payload = interrupts[0].value if interrupts else {}
                yield _sse("interrupt", payload)
                return
            for node_name, node_output in chunk.items():
                yield _sse("node_completed", {"node": node_name})
                if isinstance(node_output, dict):
                    yield _sse("state_update", node_output)
        snapshot = await graph.aget_state(config)
        yield _sse("done", {"state": snapshot.values})
    except Exception as exc:
        yield _sse("error", {"detail": str(exc)})


@app.get("/api/trips")
async def list_trips(current_user: UserPublic = Depends(get_current_user)) -> list[dict[str, Any]]:
    async with aiosqlite.connect(app.state.sqlite_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT thread_id, title, destination_summary, dates_summary, updated_at
            FROM trip_threads
            WHERE user_id = ?
            ORDER BY updated_at DESC
            """,
            (current_user.id,),
        )
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


@app.post("/api/trips/start")
async def start_trip(
    body: StartTripRequest,
    current_user: UserPublic = Depends(get_current_user),
    x_gemini_key: str | None = Header(default=None),
    x_serpapi_key: str | None = Header(default=None),
    x_tavily_key: str | None = Header(default=None),
) -> StreamingResponse:
    await _check_and_record_quota(current_user.id, "new_trip", byok_gemini=x_gemini_key)
    thread_id = body.thread_id or str(uuid.uuid4())
    prefs = body.preferences or TripPreferences()
    title = ", ".join(prefs.destinations) if prefs.destinations else (body.prompt[:40] or "New Trip")
    dates_summary = f"{prefs.start_date} - {prefs.end_date}" if prefs.start_date and prefs.end_date else ""

    async with aiosqlite.connect(app.state.sqlite_path) as db:
        await db.execute(
            """
            INSERT OR REPLACE INTO trip_threads (thread_id, user_id, title, destination_summary, dates_summary, updated_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (thread_id, current_user.id, title, title, dates_summary),
        )
        await db.commit()

    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {
        "user_prompt": body.prompt,
        "preferences": prefs,
        "byok_keys": {
            "gemini": x_gemini_key,
            "serpapi": x_serpapi_key,
            "tavily": x_tavily_key,
        },
    }
    return StreamingResponse(
        _stream_graph_run(app.state.graph, initial_state, config),
        media_type="text/event-stream",
    )


@app.post("/api/trips/{thread_id}/resume")
async def resume_trip(
    thread_id: str,
    body: ResumeTripRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> StreamingResponse:
    await _verify_thread_owner(thread_id, current_user.id)
    config = {"configurable": {"thread_id": thread_id}}
    return StreamingResponse(
        _stream_graph_run(app.state.graph, Command(resume=body.resume_payload), config),
        media_type="text/event-stream",
    )


@app.post("/api/trips/{thread_id}/message")
async def message_trip(
    thread_id: str,
    body: MessageTripRequest,
    current_user: UserPublic = Depends(get_current_user),
    x_gemini_key: str | None = Header(default=None),
) -> StreamingResponse:
    await _verify_thread_owner(thread_id, current_user.id)
    await _check_and_record_quota(current_user.id, "refinement", byok_gemini=x_gemini_key)
    config = {"configurable": {"thread_id": thread_id}}
    return StreamingResponse(
        _stream_graph_run(
            app.state.graph,
            {"refinement_instruction": body.message},
            config,
        ),
        media_type="text/event-stream",
    )


@app.get("/api/trips/{thread_id}")
async def get_trip(
    thread_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> dict[str, Any]:
    await _verify_thread_owner(thread_id, current_user.id)
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = await app.state.graph.aget_state(config)
    pending_interrupt = None
    for task in getattr(snapshot, "tasks", ()) or ():
        interrupts = getattr(task, "interrupts", ()) or ()
        if interrupts:
            pending_interrupt = interrupts[0].value
            break
    return {
        "thread_id": thread_id,
        "state": snapshot.values,
        "next": list(snapshot.next or ()),
        "interrupt": pending_interrupt,
    }
