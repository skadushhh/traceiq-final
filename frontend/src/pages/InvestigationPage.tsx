import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  ClipboardCheck,
  HelpCircle,
  Play,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Wrench,
} from "lucide-react";
import { api } from "../api/client";
import type {
  EvidenceItem,
  IncidentSummary,
  InvestigationRecord,
  ReviewStatus,
} from "../types";
import {
  AnalysisModeBadge,
  ReviewBadge,
  SeverityBadge,
  SimulatedTag,
} from "../components/Badges";
import { EvidenceDrawer } from "../components/EvidenceDrawer";

const PIPELINE_STAGES = [
  "Loading incident telemetry from store",
  "Normalizing OpenTelemetry signals & redacting secrets",
  "Correlating time windows & service dependency paths",
  "Running Gemini AI / deterministic root-cause reasoning",
  "Verifying evidence IDs & persisting investigation",
];

export const InvestigationPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState(
    searchParams.get("incident") || "INC-2026-001"
  );
  const [forceFallback, setForceFallback] = useState(false);
  const [requestedBy, setRequestedBy] = useState("oncall-sre@traceiq");
  const [running, setRunning] = useState(false);
  const [stageIndex, setStageIndex] = useState(0);
  const [investigation, setInvestigation] = useState<InvestigationRecord | null>(null);
  const [incidentEvidence, setIncidentEvidence] = useState<Record<string, EvidenceItem>>({});
  const [drawerItem, setDrawerItem] = useState<EvidenceItem | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Engineer review state
  const [reviewStatus, setReviewStatus] = useState<Exclude<ReviewStatus, "pending">>("confirmed");
  const [reviewer, setReviewer] = useState("sre-oncall@traceiq");
  const [reviewNotes, setReviewNotes] = useState("");
  const [confirmedHypId, setConfirmedHypId] = useState("");
  const [savingReview, setSavingReview] = useState(false);
  const [reviewSavedMsg, setReviewSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    api.listIncidents().then((list) => {
      setIncidents(list);
      const paramInc = searchParams.get("incident");
      const paramInv = searchParams.get("id");
      if (paramInv) {
        api
          .getInvestigation(paramInv)
          .then((rec) => {
            setInvestigation(rec);
            setSelectedIncidentId(rec.incident_id);
            hydrateReviewForm(rec);
            loadEvidenceMap(rec.incident_id);
          })
          .catch((err) => setError(err instanceof Error ? err.message : "Failed to load investigation"));
      } else if (paramInc) {
        setSelectedIncidentId(paramInc);
        loadLatestForIncident(paramInc);
      } else if (list.length > 0) {
        setSelectedIncidentId(list[0].id);
        loadLatestForIncident(list[0].id);
      }
    });
  }, []);

  const hydrateReviewForm = (rec: InvestigationRecord) => {
    if (rec.review.status !== "pending") {
      setReviewStatus(rec.review.status);
    } else {
      setReviewStatus("confirmed");
    }
    setReviewer(rec.review.reviewer || "sre-oncall@traceiq");
    setReviewNotes(rec.review.notes || "");
    setConfirmedHypId(rec.review.confirmed_hypothesis_id || rec.hypotheses[0]?.id || "");
  };

  const loadEvidenceMap = async (incId: string) => {
    try {
      const items = await api.getIncidentEvidence(incId);
      const map: Record<string, EvidenceItem> = {};
      for (const item of items) map[item.id] = item;
      setIncidentEvidence(map);
    } catch {
      setIncidentEvidence({});
    }
  };

  const loadLatestForIncident = async (incId: string) => {
    loadEvidenceMap(incId);
    try {
      const list = await api.listInvestigations(incId);
      if (list.length > 0) {
        setInvestigation(list[0]);
        hydrateReviewForm(list[0]);
      } else {
        setInvestigation(null);
      }
    } catch {
      setInvestigation(null);
    }
  };

  const handleIncidentChange = (newId: string) => {
    setSelectedIncidentId(newId);
    setReviewSavedMsg(null);
    setSearchParams({ incident: newId });
    loadLatestForIncident(newId);
  };

  const handleStartInvestigation = async () => {
    if (!selectedIncidentId) return;
    setRunning(true);
    setError(null);
    setReviewSavedMsg(null);
    setStageIndex(0);

    const interval = setInterval(() => {
      setStageIndex((prev) => (prev < PIPELINE_STAGES.length - 1 ? prev + 1 : prev));
    }, 260);

    try {
      const created = await api.createInvestigation({
        incident_id: selectedIncidentId,
        force_fallback: forceFallback,
        requested_by: requestedBy.trim() || "oncall-sre",
      });
      setStageIndex(PIPELINE_STAGES.length - 1);
      setInvestigation(created);
      hydrateReviewForm(created);
      await loadEvidenceMap(created.incident_id);
      setSearchParams({ incident: created.incident_id, id: created.id });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Investigation failed");
    } finally {
      clearInterval(interval);
      setRunning(false);
    }
  };

  const handleSubmitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!investigation) return;
    setSavingReview(true);
    setReviewSavedMsg(null);
    setError(null);
    try {
      const updated = await api.reviewInvestigation(investigation.id, {
        status: reviewStatus,
        reviewer: reviewer.trim() || "sre-oncall",
        notes: reviewNotes,
        confirmed_hypothesis_id:
          reviewStatus === "confirmed" ? confirmedHypId || null : null,
      });
      setInvestigation(updated);
      setReviewSavedMsg("Engineer review persisted to SQLite audit record.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save review");
    } finally {
      setSavingReview(false);
    }
  };

  const openEvidenceById = (evId: string) => {
    const found = incidentEvidence[evId];
    if (found) setDrawerItem(found);
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-2xl font-bold tracking-tight text-white">AI Root-Cause Investigation</h1>
          <SimulatedTag />
        </div>
        <p className="mt-1 text-sm text-slate-400">
          Correlate OpenTelemetry signals, generate verified root-cause hypotheses, inspect evidence IDs, and record human SRE review.
        </p>
      </div>

      {/* Control Panel */}
      <div className="glass-card rounded-2xl p-5">
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12 lg:items-end">
          <div className="lg:col-span-5">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
              Select Incident
            </label>
            <select
              value={selectedIncidentId}
              onChange={(e) => handleIncidentChange(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950/90 px-3.5 py-2.5 text-sm text-white focus:border-cyan-400 focus:outline-none"
            >
              {incidents.map((inc) => (
                <option key={inc.id} value={inc.id}>
                  {inc.id} · [{inc.severity.toUpperCase()}] {inc.title}
                </option>
              ))}
            </select>
          </div>

          <div className="lg:col-span-3">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
              Investigating Engineer
            </label>
            <input
              type="text"
              value={requestedBy}
              onChange={(e) => setRequestedBy(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950/90 px-3.5 py-2.5 text-sm text-white focus:border-cyan-400 focus:outline-none"
            />
          </div>

          <div className="lg:col-span-2">
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2.5 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={forceFallback}
                onChange={(e) => setForceFallback(e.target.checked)}
                className="rounded border-slate-600 bg-slate-900 text-cyan-400"
              />
              Force Rule Fallback
            </label>
          </div>

          <div className="lg:col-span-2">
            <button
              onClick={handleStartInvestigation}
              disabled={running || !selectedIncidentId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-4 py-2.5 text-xs font-semibold text-slate-950 shadow-glow hover:brightness-110 disabled:opacity-50"
            >
              {running ? (
                <>
                  <RefreshCw className="h-4 w-4 animate-spin" /> Analyzing…
                </>
              ) : (
                <>
                  <Play className="h-4 w-4" /> Start Investigation
                </>
              )}
            </button>
          </div>
        </div>

        {/* Live Progress Bar */}
        {running && (
          <div className="mt-5 rounded-xl border border-cyan-500/30 bg-cyan-950/20 p-4">
            <div className="flex items-center justify-between text-xs font-semibold text-cyan-200">
              <span className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 animate-pulse text-cyan-400" />
                Executing 12-Step Read-Only Investigation Pipeline
              </span>
              <span className="font-mono">
                Step {stageIndex + 1}/{PIPELINE_STAGES.length}
              </span>
            </div>
            <div className="mt-3 space-y-1.5">
              {PIPELINE_STAGES.map((stage, idx) => (
                <div key={stage} className="flex items-center gap-2 text-xs">
                  <span
                    className={`h-2 w-2 rounded-full ${
                      idx <= stageIndex ? "bg-cyan-400" : "bg-slate-700"
                    }`}
                  />
                  <span className={idx <= stageIndex ? "text-slate-100" : "text-slate-500"}>
                    {stage}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      {!investigation && !running && (
        <div className="glass-card rounded-2xl p-10 text-center">
          <BrainCircuit className="mx-auto h-10 w-10 text-cyan-400/70" />
          <h2 className="mt-3 text-lg font-semibold text-white">No Investigation Yet for {selectedIncidentId}</h2>
          <p className="mt-1 text-sm text-slate-400">
            Click <strong>Start Investigation</strong> above to correlate logs, metrics, traces, and events and generate evidence-backed hypotheses.
          </p>
        </div>
      )}

      {investigation && (
        <div className="space-y-6">
          {/* Executive Summary & Mode Banner */}
          <div className="glass-card rounded-2xl p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-sm font-semibold text-cyan-300">
                  {investigation.id}
                </span>
                <AnalysisModeBadge
                  mode={investigation.analysis_mode}
                  label={investigation.analysis_label}
                />
                <ReviewBadge status={investigation.review.status} />
                {investigation.is_simulated_telemetry && <SimulatedTag compact />}
              </div>
              <div className="font-mono text-xs text-slate-400">
                Model: <span className="text-slate-200">{investigation.model_used}</span> · Duration:{" "}
                <span className="text-cyan-300">{investigation.duration_ms}ms</span> · Redacted fields:{" "}
                <span className="text-emerald-300">
                  {investigation.correlation_summary.redacted_fields_count}
                </span>
              </div>
            </div>

            <h2 className="mt-3 text-xl font-bold text-white">{investigation.incident_title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-200">
              {investigation.executive_summary}
            </p>

            {investigation.fallback_reason && (
              <div className="mt-3 rounded-xl border border-indigo-400/30 bg-indigo-950/30 px-3.5 py-2.5 text-xs text-indigo-200">
                <strong>Fallback Notice:</strong> {investigation.fallback_reason}
              </div>
            )}

            <div className="mt-3 flex items-start gap-2 rounded-xl border border-emerald-500/25 bg-emerald-950/20 px-3.5 py-2.5 text-xs text-emerald-200">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
              <span>{investigation.human_control_notice}</span>
            </div>

            {investigation.invalid_evidence_flags.length > 0 && (
              <div className="mt-3 rounded-xl border border-rose-500/40 bg-rose-950/30 p-3.5 text-xs text-rose-200">
                <div className="flex items-center gap-1.5 font-semibold">
                  <ShieldAlert className="h-4 w-4" />
                  {investigation.invalid_evidence_flags.length} Unverified Evidence Reference(s) Rejected
                </div>
                <ul className="mt-1.5 list-disc pl-5 space-y-0.5">
                  {investigation.invalid_evidence_flags.map((flag, i) => (
                    <li key={i}>
                      <span className="font-mono">{flag.invalid_evidence_id}</span> ({flag.hypothesis_id}): {flag.reason}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Ranked Root-Cause Hypotheses */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-white">
                Ranked Root-Cause Hypotheses ({investigation.hypotheses.length})
              </h3>
              <span className="text-xs text-slate-400">
                Click any Evidence ID pill to inspect raw OpenTelemetry payload
              </span>
            </div>

            {investigation.hypotheses.map((hyp) => {
              const pct = Math.round(hyp.confidence_score * 100);
              return (
                <div key={hyp.id} className="glass-card rounded-2xl p-6 space-y-4">
                  <div className="flex flex-col justify-between gap-3 md:flex-row md:items-start">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-lg bg-cyan-500/20 px-2.5 py-1 font-mono text-xs font-bold text-cyan-200">
                          RANK #{hyp.rank} · {hyp.id}
                        </span>
                        <span className="rounded-md border border-slate-700 bg-slate-900 px-2.5 py-0.5 font-mono text-xs text-blue-300">
                          Service: {hyp.affected_service}
                        </span>
                      </div>
                      <h4 className="mt-2 text-lg font-semibold text-white">{hyp.title}</h4>
                    </div>

                    <div className="min-w-[200px] rounded-xl border border-slate-800 bg-slate-950/70 p-3">
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-slate-400">Confidence Estimate</span>
                        <span className="font-mono text-sm font-bold text-cyan-300">{pct}%</span>
                      </div>
                      <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full rounded-full ${
                            pct >= 75 ? "bg-cyan-400" : pct >= 45 ? "bg-amber-400" : "bg-rose-400"
                          }`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <div className="mt-1 text-[10px] text-slate-400">{hyp.confidence_label}</div>
                    </div>
                  </div>

                  <p className="text-sm leading-relaxed text-slate-200">{hyp.explanation}</p>

                  <div className="rounded-xl border border-slate-800/90 bg-slate-950/60 p-3.5 text-xs text-slate-300">
                    <div>
                      <strong className="text-cyan-300">Confidence Rationale:</strong>{" "}
                      {hyp.confidence_rationale}
                    </div>
                    <div className="mt-1 text-[11px] italic text-slate-400">
                      {hyp.confidence_disclaimer}
                    </div>
                  </div>

                  {/* Supporting & Contradicting Evidence */}
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div className="rounded-xl border border-cyan-500/20 bg-cyan-950/15 p-4">
                      <div className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
                        Verified Supporting Evidence ({hyp.supporting_evidence_ids.length})
                      </div>
                      {hyp.supporting_evidence_ids.length === 0 ? (
                        <p className="mt-2 text-xs text-slate-400">
                          No verified supporting evidence IDs available.
                        </p>
                      ) : (
                        <div className="mt-2 flex flex-wrap gap-2">
                          {hyp.supporting_evidence_ids.map((eid) => (
                            <button
                              key={eid}
                              onClick={() => openEvidenceById(eid)}
                              className="rounded-lg border border-cyan-400/40 bg-cyan-500/15 px-2.5 py-1 font-mono text-xs font-medium text-cyan-100 hover:bg-cyan-500/30"
                            >
                              {eid} ↗
                            </button>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
                      <div className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                        Contradicting / Narrowing Evidence ({hyp.contradicting_evidence_ids.length})
                      </div>
                      {hyp.contradicting_evidence_ids.length === 0 ? (
                        <p className="mt-2 text-xs text-slate-500">
                          No contradicting evidence signals recorded.
                        </p>
                      ) : (
                        <div className="mt-2 flex flex-wrap gap-2">
                          {hyp.contradicting_evidence_ids.map((eid) => (
                            <button
                              key={eid}
                              onClick={() => openEvidenceById(eid)}
                              className="rounded-lg border border-amber-400/40 bg-amber-500/15 px-2.5 py-1 font-mono text-xs font-medium text-amber-200 hover:bg-amber-500/25"
                            >
                              {eid} ↗
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Missing Evidence & Suggested Diagnostic Steps */}
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
                      <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-amber-300">
                        <HelpCircle className="h-3.5 w-3.5" /> Missing Evidence & Gaps
                      </div>
                      <ul className="mt-2 space-y-1.5 text-xs text-slate-300">
                        {hyp.missing_evidence.map((m, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
                            <span>{m}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
                      <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-blue-300">
                        <Wrench className="h-3.5 w-3.5" /> Suggested Read-Only Diagnostic Steps
                      </div>
                      <ul className="mt-2 space-y-1.5 text-xs text-slate-300">
                        {hyp.suggested_diagnostic_steps.map((step, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <span className="font-mono text-cyan-400">{idx + 1}.</span>
                            <span>{step}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Observed Facts vs Alternatives & Uncertainty */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="glass-card rounded-2xl p-5 lg:col-span-7">
              <h3 className="flex items-center gap-2 text-base font-semibold text-white">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Observed Telemetry Facts (Ground Truth)
              </h3>
              <p className="mt-1 text-xs text-slate-400">
                Directly extracted from normalized OpenTelemetry records — separate from AI explanations.
              </p>
              <ul className="mt-3 space-y-2 font-mono text-xs text-slate-300">
                {investigation.observed_facts.map((fact, idx) => (
                  <li key={idx} className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 leading-relaxed">
                    {fact}
                  </li>
                ))}
              </ul>
            </div>

            <div className="space-y-6 lg:col-span-5">
              <div className="glass-card rounded-2xl p-5">
                <h3 className="flex items-center gap-2 text-base font-semibold text-white">
                  <AlertCircle className="h-4 w-4 text-amber-400" /> Alternative Explanations & Uncertainty
                </h3>
                <div className="mt-3 space-y-3 text-xs">
                  <div>
                    <div className="font-semibold uppercase tracking-wider text-slate-400">
                      Alternative Explanations
                    </div>
                    <ul className="mt-1.5 space-y-1.5 text-slate-300">
                      {investigation.alternative_explanations.map((alt, idx) => (
                        <li key={idx}>• {alt}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="border-t border-slate-800 pt-3">
                    <div className="font-semibold uppercase tracking-wider text-slate-400">
                      Uncertainty Notes
                    </div>
                    <ul className="mt-1.5 space-y-1.5 text-slate-400">
                      {investigation.uncertainty_notes.map((note, idx) => (
                        <li key={idx}>• {note}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>

              {/* Engineer Review Form */}
              <form onSubmit={handleSubmitReview} className="glass-card rounded-2xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="flex items-center gap-2 text-base font-semibold text-white">
                    <ClipboardCheck className="h-4 w-4 text-cyan-400" /> Engineer Review & Approval
                  </h3>
                  <ReviewBadge status={investigation.review.status} />
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs text-slate-400">Decision</label>
                    <select
                      value={reviewStatus}
                      onChange={(e) =>
                        setReviewStatus(e.target.value as Exclude<ReviewStatus, "pending">)
                      }
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                    >
                      <option value="confirmed">Confirm Root-Cause Hypothesis</option>
                      <option value="further_investigation">Request Further Investigation</option>
                      <option value="rejected">Reject Hypotheses</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-slate-400">Reviewer</label>
                    <input
                      type="text"
                      required
                      value={reviewer}
                      onChange={(e) => setReviewer(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                    />
                  </div>
                </div>

                {reviewStatus === "confirmed" && investigation.hypotheses.length > 0 && (
                  <div>
                    <label className="block text-xs text-slate-400">Confirmed Hypothesis</label>
                    <select
                      value={confirmedHypId}
                      onChange={(e) => setConfirmedHypId(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                    >
                      {investigation.hypotheses.map((h) => (
                        <option key={h.id} value={h.id}>
                          {h.id}: {h.title}
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div>
                  <label className="block text-xs text-slate-400">Verification Notes</label>
                  <textarea
                    rows={3}
                    value={reviewNotes}
                    onChange={(e) => setReviewNotes(e.target.value)}
                    placeholder="Record verification findings, external checks, or follow-up tickets…"
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white placeholder-slate-500"
                  />
                </div>

                {reviewSavedMsg && (
                  <p className="text-xs font-medium text-emerald-300">{reviewSavedMsg}</p>
                )}

                <button
                  type="submit"
                  disabled={savingReview}
                  className="w-full rounded-xl border border-cyan-400/40 bg-cyan-500/15 py-2.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-50"
                >
                  {savingReview ? "Saving Review…" : "Save Engineer Review"}
                </button>
              </form>
            </div>
          </div>
        </div>
      )}

      <EvidenceDrawer item={drawerItem} onClose={() => setDrawerItem(null)} />
    </div>
  );
};
