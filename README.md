# TRACEIQ — AI-Powered Root Cause Investigation for Cloud-Native Systems

> **From Cloud Incidents to Evidence-Backed Answers.**  
> **CODE RED 2026 — Challenge 02**

TRACEIQ is a dark-mode cloud observability and root-cause investigation MVP that correlates OpenTelemetry-compatible logs, metrics, distributed traces, and Kubernetes/system events to generate evidence-backed root-cause hypotheses with strict verification and human-in-the-loop SRE review.

---

## Core Design Principles & Safety Guardrails

- **Evidence-Grounded Reasoning**: Every root-cause hypothesis must cite real stored evidence IDs. Any fabricated or nonexistent evidence reference returned by an AI model is automatically rejected, flagged, and causes confidence penalties.
- **Facts vs. Hypotheses**: Observed OpenTelemetry telemetry facts are separated visually and structurally from AI-generated or deterministic fallback explanations. Confidence scores are explicitly labeled as *investigative estimates, not probability guarantees*.
- **Strictly Read-Only**: TRACEIQ never restarts pods, alters configs, or deploys changes to production. Engineer verification and approval are required for any remediation action.
- **Secret Redaction**: Credentials, bearer tokens, API keys, passwords, and email addresses are automatically redacted before telemetry context is serialized for Gemini.
- **Honest Integration & Simulation Status**: When external Prometheus, Jaeger, or OpenTelemetry backends are not configured, TRACEIQ runs on clearly labeled simulated demo data and never pretends external telemetry sources are connected.

---

## Architecture Overview

```
┌───────────────────────────────────────────────────────────────────────────┐
│                React + TypeScript + Vite + Tailwind Dashboard             │
│  Overview · Incidents · AI Investigation · Evidence · Topology · Reports  │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ REST / JSON (Vite proxy -> :8000)
┌──────────────────────────────────▼────────────────────────────────────────┐
│                          FastAPI Backend (Python)                         │
│  REST API (/api/*) + OpenAPI Swagger (/docs) + Strict Pydantic v2 Schemas │
└───────────┬──────────────────────────┬────────────────────────┬───────────┘
            │                          │                        │
┌───────────▼───────────┐  ┌───────────▼────────────┐  ┌────────▼───────────┐
│  Telemetry Layer      │  │ Investigation Engine   │  │ Storage Layer      │
│  • OTel Normalizer    │  │ • Evidence Processor   │  │ • StorageRepository│
│  • Secret Redactor    │  │ • Correlation Engine   │  │ • SQLiteStorage    │
│  • Prometheus Adapter │  │ • Gemini SDK Client    │  │   (WAL, modular    │
│  • Jaeger Adapter     │  │ • Deterministic Rules  │  │    for PostgreSQL) │
│  • 8 Demo Scenarios   │  │ • Evidence ID Verifier │  └────────────────────┘
└───────────────────────┘  └────────────────────────┘
```

### 12-Step Investigation Engine Flow
1. Engineer selects an incident in the dashboard.
2. Backend loads the incident and all related OpenTelemetry telemetry from SQLite.
3. Evidence processor normalizes logs, metrics, traces, and events and extracts ground-truth observed facts while redacting sensitive values.
4. Correlation engine computes time windows, affected services, dependency propagation paths, and anomaly highlights.
5. Structured, compact, redacted context is assembled.
6. Google Gemini (`google-genai` SDK) analyzes the evidence (with bounded retries/timeouts), or safely falls back to the deterministic rule-based analyzer when Gemini is unconfigured, rate-limited, or unreachable.
7. Output is validated against strict Pydantic v2 schemas (`RawAIAnalysisPayload`).
8. Every hypothesis is linked to actual evidence IDs in the incident's evidence index.
9. Nonexistent/fabricated evidence IDs are rejected, recorded in `invalid_evidence_flags`, and reduce hypothesis confidence.
10. Completed investigation record (with exact measured duration) is persisted to SQLite.
11. Results render in the interactive dashboard with inspectable evidence drawers.
12. Engineer confirms, rejects, or requests further investigation with persistent audit notes.

---

## Included Demo Incident Scenarios (Simulated OTel Telemetry)

1. **`INC-2026-001` — Payment service latency**: `payment-service` p99 spike (4,820ms), external PSP timeout traces, 98.5% pool saturation, secondary `ledger-db` lock holding *(includes a pre-completed baseline investigation `INV-20261209-PAY001`)*.
2. **`INC-2026-002` — Database response delay**: `orders-db` sequential scan lock contention after index drop migration.
3. **`INC-2026-003` — Service unavailable**: `inventory-service` HTTP 503 outage (0/4 ready pods, CrashLoopBackOff).
4. **`INC-2026-004` — CPU exhaustion**: `recommendation-engine` 99.4% CPU saturation and 82% CFS throttling.
5. **`INC-2026-005` — Memory exhaustion**: `analytics-worker` unbounded cache growth ending in OOMKilled (exit 137).
6. **`INC-2026-006` — Failed service dependency**: `notification-service` failures caused by expired TLS certificate on `smtp-relay-adapter`.
7. **`INC-2026-007` — Configuration regression**: `auth-service` HTTP 401 spike after ConfigMap v42 `JWKS_ISSUER_URI` mismatch.
8. **`INC-2026-008` — Increased application error rate**: `checkout-service` 18.6% HTTP 5xx spike after v2.4.0 canary schema regression.

---

## Quick Start on Windows (Recommended)

1. Install **Python 3.11+** and **Node.js 20 LTS+**.
2. Copy `.env.example` to `.env` (optional: add your `GEMINI_API_KEY`; leave blank to run in deterministic fallback mode).
3. Double-click **`start_traceiq.bat`** (or run `.\start_traceiq.bat` in PowerShell / Command Prompt).
   - It automatically installs any missing dependencies, launches the FastAPI backend (`http://127.0.0.1:8000`) and React dashboard (`http://127.0.0.1:5173`), checks `/api/health`, and opens the browser.

For teammate onboarding and live presentation steps, see:
- **`TEAM_HANDOVER.md`** — Exact setup checklist for teammates on Windows.
- **`DEMO_GUIDE.md`** — Step-by-step walkthrough for demonstrating the `INC-2026-001` payment-service latency incident.

---

## Prerequisites

- **Python 3.11+** (tested on Python 3.14)
- **Node.js 20+ / npm 10+** (tested on Node.js v22.14.0)

---

## Backend Setup & Launch

1. Create a local environment file from `.env.example` (never commit `.env`):
   ```powershell
   Copy-Item .env.example .env
   ```
2. Install Python dependencies (if not already installed):
   ```powershell
   python -m pip install -r requirements.txt
   ```
3. Start the FastAPI backend server:
   ```powershell
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   - Backend API: `http://127.0.0.1:8000`
   - Interactive OpenAPI / Swagger Docs: `http://127.0.0.1:8000/docs`
   - ReDoc Documentation: `http://127.0.0.1:8000/redoc`

---

## Frontend Setup & Launch

1. Install frontend dependencies:
   ```powershell
   cd frontend
   npm install
   ```
   *(On Windows PowerShell with restricted script execution policy, use `npm.cmd install` and `npm.cmd run dev`.)*
2. Start the Vite development server:
   ```powershell
   npm run dev
   ```
3. Open the dashboard at `http://127.0.0.1:5173` (API requests to `/api/*` automatically proxy to `http://127.0.0.1:8000`).

---

## Gemini AI Configuration

Set your API key in `.env` (never hardcode keys in source files):

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TIMEOUT_SECONDS=25
GEMINI_MAX_RETRIES=2
```

- When `GEMINI_API_KEY` is configured, TRACEIQ invokes the official `google-genai` Python SDK with strict JSON schema output.
- When `GEMINI_API_KEY` is blank—or if a quota/network error occurs—TRACEIQ seamlessly switches to its **Deterministic Rule-Based Fallback Analyzer** and clearly labels the result in both API responses and the UI.

---

## REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Application, SQLite, Gemini, and read-only safety health status |
| `GET` | `/api/incidents` | List incidents with optional `severity`, `status`, `service`, `search` filters |
| `GET` | `/api/incidents/{incident_id}` | Detailed incident view with impact, symptoms, timeline, and evidence counts |
| `GET` | `/api/incidents/{incident_id}/evidence` | Incident telemetry (`log`, `metric`, `trace`, `event`) with hypothesis links |
| `GET` | `/api/evidence` | Cross-incident Evidence Explorer search |
| `GET` | `/api/investigations` | List persisted investigations (newest first) |
| `POST` | `/api/investigations` | Start and run a new root-cause investigation |
| `GET` | `/api/investigations/{investigation_id}` | Fetch a stored investigation report |
| `POST` | `/api/investigations/{investigation_id}/review` | Submit SRE review (`confirmed`, `rejected`, `further_investigation`) |
| `GET` | `/api/services` | Service health catalog, dependency edges, and active affected paths |
| `GET` | `/api/metrics/summary` | Overview dashboard KPIs (average duration computed strictly from stored runs) |
| `GET` | `/api/settings` | Gemini configuration, telemetry adapter statuses, and safety settings |
| `POST` | `/api/demo/reset` | Reset local SQLite database to the 8 seeded demo scenarios & baseline report |

---

## Running Backend Tests

Execute the full Pytest suite from the project root:

```powershell
python -m pytest backend/tests -v
```

Covered test cases include health checks, incident filtering, evidence retrieval, investigation creation, strict Pydantic validation, fabricated evidence ID rejection, secret redaction before Gemini context, engineer review workflow, Gemini quota/unavailable fallback, missing-telemetry handling, invalid request error codes, and demo data reset.

---

## 2-Minute Demo Walkthrough

1. Open **Overview Dashboard** (`http://127.0.0.1:5173`) to view the 8 seeded incidents, severity chart, service health breakdown, and real average investigation duration (`842ms` from the pre-seeded payment-service baseline).
2. Navigate to **Incidents** -> click **INC-2026-001 (Payment Service Tail Latency Spike)** to inspect the timeline, metrics, logs, traces, and click any evidence item to open the raw OpenTelemetry inspector drawer.
3. Click **Run AI Investigation** (or open **AI Investigation** and pick any incident such as `INC-2026-002` Database Response Delay or `INC-2026-007` Configuration Regression) and click **Start Investigation**.
4. Inspect the ranked root-cause hypotheses, confidence rationale, missing evidence, read-only diagnostic steps, and click any **Supporting Evidence ID pill** to verify the underlying telemetry.
5. Submit an **Engineer Review** decision (Confirm / Reject / Further Investigation) and verify it persists under **Investigation Reports** where you can export JSON or print a formatted report.
6. Visit **Service Dependency Map** to highlight incident blast radii across the 14-service simulated topology, and **Settings** to inspect adapter statuses or trigger **Reset Demo Data**.

---

## Known Limitations

- **Simulated Demo Telemetry by Default**: Prometheus, Jaeger, and OTLP adapters are implemented for read-only HTTP queries when endpoints are provided, but default to simulated local OpenTelemetry demo data when unconfigured.
- **Single-Node SQLite Storage**: Optimized for zero-config local MVP execution. The `StorageRepository` abstract interface in `backend/storage/base.py` is designed for clean migration to PostgreSQL in multi-replica production deployments.
- **No Built-in Authentication**: Intended for local/hackathon demos; production deployments should place TRACEIQ behind SSO/OAuth2 and RBAC.
- **Read-Only Scope**: By design, remediation steps are advisory only and require human SRE execution.
