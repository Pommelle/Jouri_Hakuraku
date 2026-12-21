import asyncio, json
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from app.workflow.graph import runtime
from app.services.persistence import checkpoint_store, event_bus

router = APIRouter()


@router.get("/{thread_id}/stream")
async def stream(thread_id: str, request: Request, last_event_id: str | None = None):
    if thread_id not in runtime.states:
        recovered = await checkpoint_store.get_state(thread_id)
        if recovered:
            runtime.states[thread_id] = recovered
    if thread_id not in runtime.states:
        raise HTTPException(404, "investigation not found")

    async def events():
        last_id = request.headers.get("Last-Event-ID") or last_event_id
        seen: set[str] = set()
        q = runtime.subscribe_queue(thread_id)
        pubsub = await event_bus.subscribe(thread_id)
        try:
            yield ": connected\n\n"
            history = list(runtime.events[thread_id])
            if not history:
                history = await checkpoint_store.get_events(thread_id)
            if last_id:
                start = next(
                    (i + 1 for i, x in enumerate(history) if x["event_id"] == last_id), 0
                )
                replay = history[start:]
            else:
                replay = history

            for item in replay:
                seen.add(item["event_id"])
                yield f"id: {item['event_id']}\nevent: {item['event']}\ndata: {json.dumps(item, ensure_ascii=False)}\n\n"
                if item["event"] in ("arbiter.completed", "workflow.failed"):
                    return

            while True:
                if await request.is_disconnected():
                    break
                queue_task = asyncio.create_task(q.get())
                redis_task = (
                    asyncio.create_task(
                        pubsub.get_message(ignore_subscribe_messages=True, timeout=20)
                    )
                    if pubsub
                    else None
                )
                tasks = {queue_task} | ({redis_task} if redis_task else set())
                done, pending = await asyncio.wait(
                    tasks, timeout=20, return_when=asyncio.FIRST_COMPLETED
                )
                for task in pending:
                    task.cancel()
                item = None
                for task in done:
                    candidate = task.result()
                    if candidate and isinstance(candidate.get("data"), str):
                        item = json.loads(candidate["data"])
                    elif candidate and "event_id" in candidate:
                        item = candidate
                if not item:
                    yield ": heartbeat\n\n"
                    continue
                if item["event_id"] in seen:
                    continue
                seen.add(item["event_id"])
                yield f"id: {item['event_id']}\nevent: {item['event']}\ndata: {json.dumps(item, ensure_ascii=False)}\n\n"
                if item["event"] in ("arbiter.completed", "workflow.failed"):
                    break
        finally:
            runtime.unsubscribe_queue(thread_id, q)
            if pubsub:
                await pubsub.unsubscribe(f"jouri:events:{thread_id}")
                await pubsub.close()

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
