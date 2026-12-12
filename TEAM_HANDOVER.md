# TRACEIQ — Team Handover Guide (Windows)

Follow these exact steps to get **TRACEIQ** running on a Windows machine from the shared ZIP file.

---

## 1. Prerequisites

Install these two runtimes if you do not already have them:
- **Python 3.11+** — https://www.python.org/downloads/ (check **"Add Python to PATH"** during setup)
- **Node.js 20 LTS+** — https://nodejs.org/

Verify both work in Command Prompt (`cmd`) or PowerShell:
```powershell
python --version
node --version
npm.cmd --version
```

---

## 2. Extract the Project

1. Unzip `TRACEIQ_Share.zip` into a clean folder (for example, `C:\Projects\TRACEIQ`).
2. Open the extracted folder so you see `README.md`, `TEAM_HANDOVER.md`, `DEMO_GUIDE.md`, `start_traceiq.bat`, `.env.example`, `backend\`, and `frontend\`.

---

## 3. Configure Your Environment (`.env`)

1. Make a copy of `.env.example` and rename it to `.env` in the project root:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` in any editor:
   - **To enable live Google Gemini AI**: paste your own key into `GEMINI_API_KEY=your_key_here`.
   - **To run without a Gemini API key**: leave `GEMINI_API_KEY=` blank. TRACEIQ will automatically run its **Deterministic Rule-Based Fallback Analyzer** and clearly label every fallback result in the UI.
3. **Never commit or share `.env` with real API keys.**

---

## 4. Launch TRACEIQ (Option A — One-Click Windows Script)

Double-click **`start_traceiq.bat`** (or run `.\start_traceiq.bat` from a terminal inside the project folder).

What `start_traceiq.bat` does automatically:
1. Checks Python and Node.js availability.
2. Creates `.env` from `.env.example` if `.env` does not exist yet.
3. Installs backend Python packages (`requirements.txt`) if missing.
4. Installs frontend npm packages (`frontend\node_modules`) if missing.
5. Opens two labeled windows:
   - **TRACEIQ Backend** (`http://127.0.0.1:8000`)
   - **TRACEIQ Frontend** (`http://127.0.0.1:5173`)
6. Waits for the backend health check to respond, then opens `http://127.0.0.1:5173` in your default browser.

> To stop the app later, close both the **TRACEIQ Backend** and **TRACEIQ Frontend** console windows.

---

## 5. Launch TRACEIQ (Option B — Manual Two-Terminal Setup)

If you prefer running each service manually:

**Terminal 1 — Backend (project root):**
```powershell
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Frontend (`frontend` folder):**
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

*(Tip: On Windows PowerShell, using `npm.cmd` avoids PowerShell script execution policy errors.)*

---

## 6. Verify Everything Works

Once running, check these URLs:
- **Dashboard UI**: `http://127.0.0.1:5173`
- **Backend Health JSON**: `http://127.0.0.1:8000/api/health`
- **Swagger / OpenAPI Docs**: `http://127.0.0.1:8000/docs`

Run the automated backend test suite from the project root:
```powershell
python -m pytest backend/tests -v
```
Expected result: **12 passed**.

---

## 7. Prepare for the Live Demo

1. Before presenting, open **Settings** (`http://127.0.0.1:5173/settings`) and click **Reset Demo Data** so the local SQLite store is back to a clean baseline (8 incidents + 1 pre-seeded payment investigation).
2. Follow **`DEMO_GUIDE.md`** for the 3-minute walkthrough of the **Payment Service Latency (`INC-2026-001`)** incident.

---

## Troubleshooting (Windows)

- **PowerShell blocks `npm`**: Use `npm.cmd` instead of `npm` (or run inside Command Prompt `cmd.exe`).
- **Port 8000 or 5173 already in use**: Close any earlier TRACEIQ terminal windows and re-run `start_traceiq.bat`.
- **Windows Smart App Control & Rollup**: `frontend\package.json` already includes the official `@rollup/wasm-node` override so `vite` runs cleanly without blocked native `.node` addons.
- **SQLite database file**: Created automatically on first startup at `data\traceiq.db`. Do not zip or commit `data\`.
