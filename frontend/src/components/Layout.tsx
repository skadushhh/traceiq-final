import React, { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BrainCircuit,
  Database,
  FileText,
  Menu,
  Network,
  Settings,
  ShieldCheck,
  X,
} from "lucide-react";
import { api } from "../api/client";
import type { HealthResponse } from "../types";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: Activity },
  { to: "/incidents", label: "Incidents", icon: AlertTriangle },
  { to: "/investigations", label: "AI Investigation", icon: BrainCircuit },
  { to: "/evidence", label: "Evidence Explorer", icon: Database },
  { to: "/topology", label: "Service Map", icon: Network },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/settings", label: "Settings", icon: Settings },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const location = useLocation();

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  return (
    <div className="flex min-h-screen bg-navy-950 text-slate-100">
      {/* Desktop Sidebar */}
      <aside className="no-print hidden w-64 shrink-0 flex-col border-r border-cyan-500/15 bg-[#060c1a]/95 lg:flex">
        <div className="border-b border-slate-800/80 px-5 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 shadow-glow">
              <BrainCircuit className="h-5 w-5 text-slate-950" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold tracking-tight text-white">TRACEIQ</span>
                <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-cyan-300">
                  MVP
                </span>
              </div>
              <p className="text-[11px] text-slate-400">Cloud Root Cause AI</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? "border border-cyan-400/30 bg-gradient-to-r from-cyan-500/15 to-blue-600/15 text-cyan-200 shadow-glow"
                    : "border border-transparent text-slate-400 hover:bg-slate-900/70 hover:text-slate-100"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-slate-800/80 p-4 space-y-2.5">
          <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/20 p-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
              <ShieldCheck className="h-4 w-4" />
              Read-Only Safety Mode
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
              Zero automated production mutations. Engineer approval required for all actions.
            </p>
          </div>

          <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2 text-xs">
            <span className="text-slate-400">Engine Mode</span>
            <span className="font-mono text-[11px] text-cyan-300">
              {health?.gemini_configured ? "Gemini AI" : "Rule Fallback"}
            </span>
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/70" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex w-64 flex-col border-r border-cyan-500/20 bg-[#060c1a] p-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <span className="text-lg font-bold text-white">TRACEIQ</span>
              <button
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-1.5 text-slate-400 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="mt-4 space-y-1">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === "/"}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium ${
                      isActive
                        ? "bg-cyan-500/15 text-cyan-200 border border-cyan-400/30"
                        : "text-slate-400 hover:bg-slate-900 hover:text-white"
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="no-print sticky top-0 z-30 flex items-center justify-between border-b border-cyan-500/15 bg-[#060c1a]/85 px-4 py-3 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-slate-800 p-2 text-slate-300 lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <p className="text-xs font-medium text-cyan-300/90">
                From Cloud Incidents to Evidence-Backed Answers
              </p>
              <p className="hidden text-[11px] text-slate-400 sm:block">
                CODE RED 2026 — Challenge 02 · OpenTelemetry-Compatible Observability Intelligence
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <span className="hidden rounded-full border border-cyan-500/30 bg-cyan-950/50 px-3 py-1 font-mono text-[11px] text-cyan-300 md:inline-flex">
              SIMULATED TELEMETRY MODE
            </span>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
                health?.status === "healthy"
                  ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                  : "border-amber-500/35 bg-amber-500/10 text-amber-300"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  health?.status === "healthy" ? "bg-emerald-400" : "bg-amber-400"
                }`}
              />
              {health?.status === "healthy" ? "Backend Online" : "Checking API"}
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
};
