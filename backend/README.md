# Jouri backend

FastAPI + Pydantic + workflow runtime for the Jouri Hakuraku OSINT engine.

## Local run

```bash
cd /home/ubuntu/jouri/backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 7301
```

## Main endpoints

- `GET /health`
- `POST /api/providers`
- `POST /api/providers/test`
- `POST /api/sources`
- `POST /api/sources/probe`
- `POST /api/investigations/start`
- `GET /api/investigations/{thread_id}/state`
- `POST /api/investigations/{thread_id}/approve-tree`
- `GET /api/investigations/{thread_id}/stream`

The runtime uses deterministic agents for local development and supports Postgres checkpoints plus Redis event fan-out when configured.

## Model roles

The default environment maps `WORKER_MODEL_NAME` to `gpt-6-mini` and
`MASTER_MODEL_NAME` to `gemini-4-argon-high` on the configured OpenAI-compatible
endpoint. Both values are runtime configuration; the provider API and the UI
can override them without changing workflow code.

## Persistence and recovery

When Postgres and Redis are available, startup creates the checkpoint and
workflow event tables automatically. Runtime state is checkpointed after each
stage, events are persisted to `workflow_events`, and published on
`jouri:events:{thread_id}` for multi-process consumers. `POST
/api/investigations/{thread_id}/retry` resumes a recoverable workflow. If either
service is unavailable, the process reports a degraded adapter and continues
with the local in-memory fallback for development.
