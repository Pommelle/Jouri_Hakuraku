# Jouri Hakuraku · 常理剥落

[中文](README.md) | **English**

![Jouri Hakuraku](jh_logo.jpeg)

**Domain-Agnostic Adversarial OSINT & Anomaly Signal Assessment Engine**

Jouri Hakuraku does not rely on an LLM to give a single free-form answer to a high-stakes question. Instead, it decomposes any hypothesis—across macro finance, corporate M&A or distress, regulatory shifts, tech launches, supply-chain disruptions, or geopolitical events—into concrete, falsifiable indicators, normalizes heterogeneous data feeds, grades evidence via the NATO Admiralty 6×6 matrix, runs a two-round Red/Blue blind debate, and reaches an auditable verdict using deterministic backend rules.

---

## Core Workflow

1. **01 · Indicator Decomposition (`Planner + HITL`)**
   - Enter any hypothesis and observation window; the `Master` model dynamically generates 8–12 domain-specific observable indicators grouped into four universal signal modalities.
   - Analysts can prune, add custom indicators, bind external data sources, or trigger one-click **Regenerate** for alternative second-order perspectives.
2. **02 · Evidence Collection & Grading (`Collector + Tagger`)**
   - Ingests normalized observations from bound sources, assigns **NATO Admiralty 6×6 ratings (`A–F × 1–6`)**, tags signal modalities, detects **Silence Flips** (abrupt drops in routine signals), and explicitly tracks unresponsive **Intelligence Gaps**.
3. **03 · Red / Blue Blind Debate (`Adversarial Arena`)**
   - Red Team (challenging complacency and highlighting phase-transition signals) and Blue Team (testing reversibility and hard blockers) debate over the exact same evidence pool across two structured rounds, with every claim bound to clickable evidence IDs.
4. **04 · Deterministic Adjudication (`Purple Arbiter`)**
   - Runs strictly in the backend using auditable threshold rules, outputting four-gauge telemetry, Say–Do Gap, desensitization alerts, a dynamic 48-hour watchlist, and an exportable Markdown brief.

---

## Universal Four-Modality Signal Taxonomy & Rules

| Modality | Code | Domain-Agnostic Definition | Weighting & Role |
| :--- | :--- | :--- | :--- |
| **Baseline Preparation (Stock)** | `STOCK` | Real resources, capital/positions, production schedules, or institutional groundwork already committed | Does not decay while uncommitted/unwithdrawn; sustained `≥21d` flags **desensitization risk** |
| **Imminent Trigger (Anomaly)** | `TRIGGER` | Short-window, high-sunk-cost irreversible actions, or abrupt **Silence Flips** in routine signals | Drives phase transition from preparation to imminent realization (`I_trigger ≥ 2`) |
| **Hard Blocker (Veto)** | `BLOCKER` | Objective legal, regulatory, financial, technical, or physical constraints | **Single-item veto** (`B_blocker ≥ 1` rules out near-term realization) |
| **Soft Narrative (Noise)** | `NARRATIVE` | Low-cost public statements, PR denials, media leaks, or verbal rhetoric | Strictly down-weighted; never offsets hard signals, used to measure **Say–Do Gap** |

Three deterministic adjudication rules (thresholds centralized in `backend/app/config/settings.py`):

- **Rule A (`IMMINENT_STRIKE` · Imminent Realization)**: `R_stock ≥ 60%` AND `I_trigger ≥ 2` AND `B_blocker == 0`
- **Rule B (`COERCIVE_STACKING` · Primed & Pending)**: `R_stock ≥ 60%` AND `I_trigger == 0` AND `B_blocker == 0`
- **Rule C (`ROUTINE_FRICTION` · Routine / Blocked)**: `R_stock < 60%` OR `B_blocker ≥ 1`

---

## Dedicated Data Source Channels

In **Settings (`Model & Sources`)**, Jouri provides three structured ingestion channels (supporting direct JSON paste, HTTP endpoints, or local files) alongside generic URL / RSS / API / File adapters:

- **`social_feed` (Discord / X / Telegram)**: Automatically maps `B2–D4` Admiralty grades based on `author_tier`, media attachments, and `independent_confirmations`.
- **`gis_sensor` (GIS Geofence / ADS-B / AIS / SAR)**: Compares `current_count` against `baseline_14d_avg` and automatically triggers `SILENCE_FLIP` on abrupt drops to zero.
- **`market_l2` (L2 Orderbook / Prediction Markets)**: Grades live market anomalies (`A1/A2`) using orderbook depth drop and `z_score` thresholds.

---

## Repository Layout

```text
jouri/
├── backend/                 # FastAPI + Pydantic v2 + SSE + Postgres/Redis persistence
│   ├── app/
│   │   ├── agents/          # Planner / Collector / Red & Blue Team / Purple Arbiter
│   │   ├── api/             # REST endpoints & SSE event stream
│   │   ├── config/          # Environment settings & adjudication thresholds
│   │   ├── schemas/         # Pydantic data contracts
│   │   ├── services/        # Model gateway, heterogeneous source adapters, persistence
│   │   └── workflow/        # Async workflow runtime
│   └── tests/               # Unit tests, API contract tests & E2E smoke tests
├── frontend/                # React 18 + TypeScript + Vite + Zustand + TailwindCSS
│   └── src/
│       ├── api/             # HTTP client & SSE subscriber
│       ├── components/      # Setup panels & four-stage interactive views
│       ├── pages/           # Main workspace
│       └── store/           # Zustand state store
└── docker-compose.yml       # Full stack (Frontend :7300 / Backend :7301 / Postgres / Redis)
```

---

## Quick Start

Default ports: **Frontend `7300`** (Vite automatically reverse-proxies `/api` and `/health` to the backend), **Backend `7301`**.

### 1. Configure Environment Variables

Copy the template and configure your OpenAI-compatible endpoint & API key (or run offline with `mock://` deterministic mode):

```bash
cp backend/.env.example backend/.env
```

### 2. Run Backend (`:7301`)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 7301
```

### 3. Run Frontend (`:7300`)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:7300` in your browser.

### 4. Docker Compose

```bash
docker compose up --build
```

---

## Testing & Verification

```bash
# Backend unit, contract & E2E smoke tests
cd backend
pytest -v tests/

# Frontend typecheck & production build
cd frontend
npm run build
```
