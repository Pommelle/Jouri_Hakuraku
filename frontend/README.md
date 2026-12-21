# Jouri frontend

React 18 + TypeScript + Vite + Zustand + TailwindCSS workspace.

## Run

```bash
npm install
npm run dev
```

Frontend runs on port `7300` by default and proxies `/api` and `/health` to the backend at `http://127.0.0.1:7301` (override target via `VITE_BACKEND_TARGET`, or override direct base URL via `VITE_API_BASE`).

The local PingFang font is bundled at `public/fonts/pingfang.ttf` and is used
as the primary UI font. The workspace restores the latest investigation from
the backend checkpoint after a page refresh.

The main flow is:

1. Test and save Worker / Master model connections.
2. Register and probe a heterogeneous source.
3. Preview normalized `RawObservation` records.
4. Submit a hypothesis to Planner.
5. Approve the indicator tree.
6. Watch Collector, debate, and Purple Arbiter events over SSE.
7. Export the final Markdown report.
