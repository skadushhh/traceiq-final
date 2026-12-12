# TRACEIQ — Live Demo Guide (Payment Service Latency Incident)

**Scenario:** `INC-2026-001` — *Payment Service Tail Latency Spike (p99 > 4.8s)*  
**Target Duration:** 2–3 minutes  
**URL:** `http://127.0.0.1:5173`

---

## Before You Start (30 Seconds)

1. Launch TRACEIQ using **`start_traceiq.bat`** and wait for `http://127.0.0.1:5173` to open.
2. Confirm the green **Backend Online** pill is visible in the top-right header.
3. *(Optional clean slate)* Open **Settings** -> click **Reset Demo Data** so the dashboard starts with all 8 seeded scenarios and 1 pre-seeded baseline payment investigation.

---

## Step-by-Step Demo Script

### Step 1 — Overview Dashboard (20 seconds)
- Start at **`/` (Overview Dashboard)**.
- Point out:
  - **Simulated Telemetry Mode** badge (TRACEIQ transparently labels demo telemetry and never pretends live Prometheus/Jaeger connections exist when unconfigured).
  - Real KPIs loaded from SQLite: **8 Total Incidents**, **Active Incidents**, **Investigations Completed**, and **Avg Investigation Duration** calculated strictly from stored runs.
  - **Incident Severity Distribution** and **Service Health Overview** charts.

### Step 2 — Inspect the Payment Service Latency Incident (30 seconds)
- Click **Incidents** in the sidebar -> click **`INC-2026-001` — Payment Service Tail Latency Spike (p99 > 4.8s)**.
- Highlight:
  - **Customer Impact**: ~14% of live checkout authorizations exceeding the 3s SLO.
  - **Affected Services**: `payment-service`, `checkout-service`, `api-gateway`, `ledger-db`.
  - **Incident Timeline**: Chronological chain from p99 spike (`EV-PAY-001`) -> PSP connection pool saturation at 98.5% (`EV-PAY-002`) -> 4,502ms external PSP timeout trace (`EV-PAY-003`) -> `checkout-service` circuit breaker tripping (`EV-PAY-006`).
  - Click **`EV-PAY-004`** (or any telemetry row) to slide open the **Evidence Inspector Drawer** showing OpenTelemetry resource tags and raw attributes.

### Step 3 — Run a Live AI / Deterministic Investigation (45 seconds)
- Click **Run AI Investigation** (top-right button on the incident page).
- Verify **`INC-2026-001`** is selected in the incident dropdown and click **Start Investigation**.
- Point out the live **12-Step Read-Only Investigation Pipeline**:
  1. Loads telemetry from SQLite.
  2. Normalizes OpenTelemetry signals and **redacts sensitive tokens** (e.g., `Bearer sk_live_...` inside `EV-PAY-004` is automatically replaced with `[REDACTED_TOKEN]` before Gemini sees it — shown in `Redacted fields: 2`).
  3. Correlates time windows and dependency paths.
  4. Runs **Google Gemini AI** (if `GEMINI_API_KEY` is configured) or cleanly switches to the clearly labeled **Deterministic Rule-Based Fallback**.
  5. Validates every cited Evidence ID against the store so nonexistent evidence can never be fabricated.

### Step 4 — Inspect Verified Hypotheses & Ground-Truth Facts (40 seconds)
- Show **Rank #1 Hypothesis**: *Upstream Payment Gateway Timeouts Exhausting Payment Connection Pool* (`payment-service`).
  - Highlight the **Confidence Estimate** bar, rationale, and explicit disclaimer (*investigative estimate, not a probability guarantee*).
  - Click a **Supporting Evidence pill** (such as **`EV-PAY-001`** or **`EV-PAY-003`**) to prove every citation links to real, inspectable telemetry.
  - Highlight **`EV-PAY-007`** under **Narrowing / Contradicting Evidence** (`fraud-check-service` stayed healthy at 92ms, ruling it out).
  - Point out **Missing Evidence & Gaps** and **Suggested Read-Only Diagnostic Steps** (no automated production restarts or mutations).
- Scroll down to show the visual separation between **Observed Telemetry Facts (Ground Truth)** and **Alternative Explanations & Uncertainty**.

### Step 5 — Human-in-the-Loop Engineer Review & Report Export (30 seconds)
- In the **Engineer Review & Approval** panel:
  - Select **Confirm Root-Cause Hypothesis** (`HYP-1`), enter a reviewer name (e.g., `demo-sre@traceiq`), add a short verification note, and click **Save Engineer Review**.
  - Notice the status badge updates immediately to **Confirmed** and persists in SQLite.
- Open **Reports** in the sidebar:
  - Show the newly persisted investigation in history.
  - Demonstrate **Export JSON** and **Print Report** buttons.

### Step 6 — Blast Radius & Safety Guardrails Wrap-Up (20 seconds)
- Open **Service Map** -> select **`INC-2026-001`** in the *Highlight Blast Radius* dropdown to visually trace `api-gateway -> checkout-service -> payment-service -> ledger-db` (clearly tagged as simulated topology).
- Briefly show **Settings** to confirm **Read-Only Telemetry Guardrail: ENFORCED**, **Automated Production Mutations: DISABLED**, and honest **Simulated Demo** telemetry adapter status.
