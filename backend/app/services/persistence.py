"""Durable workflow state and event infrastructure.

The adapters are deliberately small: Runtime owns workflow semantics while this
module owns checkpoint durability and cross-process event fan-out. If the
database or Redis is unavailable, the in-process stores remain usable for local
development and the failure is surfaced through ``degraded``.
"""
from __future__ import annotations
import json
from datetime import datetime
from collections import defaultdict
from typing import Any

try:
    import asyncpg
except ImportError:  # local syntax-only environments
    asyncpg = None
try:
    import redis.asyncio as redis
except ImportError:  # local syntax-only environments
    redis = None

from app.config.settings import settings


class CheckpointStore:
    def __init__(self) -> None:
        self.pool: asyncpg.Pool | None = None
        self.memory: dict[str, dict[str, Any]] = {}
        self.degraded = False

    async def connect(self) -> None:
        if self.pool or asyncpg is None:
            return
        try:
            url = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")
            self.pool = await asyncpg.create_pool(url, min_size=1, max_size=5, timeout=3)
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS investigation_checkpoints (
                      thread_id TEXT PRIMARY KEY,
                      state JSONB NOT NULL,
                      updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    );
                    CREATE TABLE IF NOT EXISTS workflow_events (
                      event_id TEXT PRIMARY KEY,
                      thread_id TEXT NOT NULL,
                      event TEXT NOT NULL,
                      stage TEXT NOT NULL,
                      created_at TIMESTAMPTZ NOT NULL,
                      payload JSONB NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS workflow_events_thread_idx
                      ON workflow_events(thread_id, created_at);
                """)
        except Exception:
            self.degraded = True
            self.pool = None

    async def save_state(self, thread_id: str, state: dict[str, Any]) -> None:
        self.memory[thread_id] = json.loads(json.dumps(state, default=str))
        if not self.pool:
            return
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    "INSERT INTO investigation_checkpoints(thread_id,state) VALUES($1,$2::jsonb) "
                    "ON CONFLICT(thread_id) DO UPDATE SET state=excluded.state,updated_at=now()",
                    thread_id, json.dumps(state, default=str),
                )
        except Exception:
            self.degraded = True

    async def get_state(self, thread_id: str) -> dict[str, Any] | None:
        if self.pool:
            try:
                async with self.pool.acquire() as conn:
                    row = await conn.fetchrow("SELECT state FROM investigation_checkpoints WHERE thread_id=$1", thread_id)
                    if row:
                        return dict(row["state"])
            except Exception:
                self.degraded = True
        return self.memory.get(thread_id)

    async def save_event(self, event: dict[str, Any]) -> None:
        if not self.pool:
            return
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    "INSERT INTO workflow_events(event_id,thread_id,event,stage,created_at,payload) "
                    "VALUES($1,$2,$3,$4,$5,$6::jsonb) ON CONFLICT DO NOTHING",
                    event["event_id"], event["thread_id"], event["event"], event["stage"],
                    datetime.fromisoformat(event["created_at"].replace("Z", "+00:00")), json.dumps(event, default=str),
                )
        except Exception:
            self.degraded = True

    async def get_events(self, thread_id: str, after_event_id: str | None = None) -> list[dict[str, Any]]:
        if not self.pool:
            return []
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(
                    "SELECT payload FROM workflow_events WHERE thread_id=$1 ORDER BY created_at,event_id",
                    thread_id,
                )
                events = [dict(row["payload"]) for row in rows]
                if after_event_id:
                    for index, event in enumerate(events):
                        if event.get("event_id") == after_event_id:
                            return events[index + 1:]
                return events
        except Exception:
            self.degraded = True
            return []


class EventBus:
    def __init__(self) -> None:
        self.client: redis.Redis | None = None
        self.degraded = False

    async def connect(self) -> None:
        try:
            self.client = redis.from_url(settings.redis_url, decode_responses=True)
            await self.client.ping()
        except Exception:
            self.client = None
            self.degraded = True

    async def publish(self, thread_id: str, event: dict[str, Any]) -> None:
        if not self.client:
            return
        try:
            await self.client.publish(f"jouri:events:{thread_id}", json.dumps(event, default=str))
        except Exception:
            self.degraded = True

    async def subscribe(self, thread_id: str):
        if not self.client:
            return None
        try:
            pubsub=self.client.pubsub()
            await pubsub.subscribe(f"jouri:events:{thread_id}")
            return pubsub
        except Exception:
            self.degraded=True
            return None


checkpoint_store = CheckpointStore()
event_bus = EventBus()
