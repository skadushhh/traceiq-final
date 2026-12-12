"""Core TRACEIQ Investigation Engine orchestrating the end-to-end 12-step root-cause workflow."""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from backend.config import Settings
from backend.engine.correlation import CorrelationEngine
from backend.engine.evidence_processor import EvidenceProcessor
from backend.engine.fallback_analyzer import DeterministicFallbackAnalyzer
from backend.engine.gemini_client import GeminiInvestigatorClient, GeminiUnavailableError
from backend.models.schemas import (
    AnalysisMode,
    EngineerReview,
    EvidenceItem,
    Hypothesis,
    IncidentDetail,
    InvalidEvidenceFlag,
    InvestigationRecord,
    InvestigationStep,
    RawAIAnalysisPayload,
    ReviewStatus,
)
from backend.storage.base import StorageRepository


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _confidence_label(score: float) -> str:
    if score >= 0.75:
        return "High (Investigative Estimate)"
    if score >= 0.45:
        return "Moderate (Investigative Estimate)"
    return "Low (Investigative Estimate)"


class InvestigationEngine:
    """Runs read-only telemetry analysis, AI/fallback reasoning, strict evidence verification, and persistence."""

    def __init__(
        self,
        storage: StorageRepository,
        cfg: Settings,
        gemini_client: Optional[GeminiInvestigatorClient] = None,
    ) -> None:
        self.storage = storage
        self.cfg = cfg
        self.evidence_processor = EvidenceProcessor()
        self.correlation_engine = CorrelationEngine()
        self.gemini_client = gemini_client or GeminiInvestigatorClient(cfg)
        self.fallback_analyzer = DeterministicFallbackAnalyzer()

    def run_investigation(
        self,
        incident_id: str,
        force_fallback: bool = False,
        requested_by: str = "oncall-sre",
    ) -> InvestigationRecord:
        t0 = time.perf_counter()
        started_at = _utc_now()
        steps: list[InvestigationStep] = []

        incident = self.storage.get_incident(incident_id)
        if incident is None:
            raise KeyError(f"Incident `{incident_id}` not found.")

        steps.append(
            InvestigationStep(
                step="Load Incident & Telemetry",
                status="completed",
                detail=f"Loaded incident {incident.id} ({incident.title}) requested by {requested_by}.",
                timestamp=_utc_now(),
            )
        )

        evidence_items = self.storage.list_evidence(incident_id=incident.id)
        _, edges = self.storage.list_services()

        bundle = self.evidence_processor.process(evidence_items)
        steps.append(
            InvestigationStep(
                step="Normalize & Redact Evidence",
                status="completed",
                detail=(
                    f"Normalized {len(bundle.items)} OTel evidence item(s); redacted "
                    f"{bundle.redacted_fields_count} sensitive value(s) prior to AI context construction."
                ),
                timestamp=_utc_now(),
            )
        )

        correlation = self.correlation_engine.correlate(incident, bundle, edges)
        steps.append(
            InvestigationStep(
                step="Correlate Signals & Dependencies",
                status="completed",
                detail=(
                    f"Correlated {len(correlation.affected_services)} service(s), "
                    f"{len(correlation.dependency_paths)} dependency path(s), and "
                    f"{len(correlation.key_anomalies)} key anomaly signal(s)."
                ),
                timestamp=_utc_now(),
            )
        )

        context_payload = self._build_ai_context(incident, bundle, correlation)

        analysis_mode: AnalysisMode
        analysis_label: str
        model_used: str
        fallback_reason: Optional[str] = None
        raw_payload: RawAIAnalysisPayload

        if force_fallback:
            analysis_mode = AnalysisMode.DETERMINISTIC_FALLBACK
            analysis_label = "Deterministic Rule-Based Fallback (Selected by Engineer)"
            model_used = "traceiq-deterministic-rules-v1"
            fallback_reason = "Engineer explicitly requested deterministic fallback analysis."
            raw_payload = self.fallback_analyzer.analyze(incident, bundle, correlation)
            steps.append(
                InvestigationStep(
                    step="Run Root-Cause Analysis",
                    status="completed",
                    detail="Executed deterministic rule-based fallback analyzer as requested.",
                    timestamp=_utc_now(),
                )
            )
        else:
            try:
                raw_payload = self.gemini_client.analyze(context_payload)
                analysis_mode = AnalysisMode.GEMINI_AI
                analysis_label = f"Gemini AI-Generated Hypotheses ({self.cfg.gemini_model})"
                model_used = self.cfg.gemini_model
                steps.append(
                    InvestigationStep(
                        step="Run Root-Cause Analysis",
                        status="completed",
                        detail=f"Gemini model `{self.cfg.gemini_model}` produced structured hypotheses.",
                        timestamp=_utc_now(),
                    )
                )
            except GeminiUnavailableError as exc:
                analysis_mode = AnalysisMode.DETERMINISTIC_FALLBACK
                analysis_label = "Deterministic Rule-Based Fallback (Gemini Unavailable)"
                model_used = "traceiq-deterministic-rules-v1"
                fallback_reason = str(exc)
                raw_payload = self.fallback_analyzer.analyze(incident, bundle, correlation)
                steps.append(
                    InvestigationStep(
                        step="Run Root-Cause Analysis",
                        status="fallback",
                        detail=f"Gemini unavailable ({exc}); safely switched to deterministic rule-based analyzer.",
                        timestamp=_utc_now(),
                    )
                )

        verified_hypotheses, invalid_flags = self.verify_and_link_hypotheses(
            raw_payload=raw_payload,
            evidence_index=bundle.evidence_index,
        )

        steps.append(
            InvestigationStep(
                step="Validate Schema & Evidence IDs",
                status="completed",
                detail=(
                    f"Validated {len(verified_hypotheses)} hypothesis(es) against actual evidence store; "
                    f"flagged/rejected {len(invalid_flags)} nonexistent evidence reference(s)."
                ),
                timestamp=_utc_now(),
            )
        )

        uncertainty_notes = list(raw_payload.uncertainty_notes)
        if invalid_flags:
            uncertainty_notes.append(
                f"{len(invalid_flags)} unverified evidence reference(s) were rejected because they do not exist in stored telemetry."
            )
        if not correlation.telemetry_complete:
            for warn in correlation.warnings:
                if warn not in uncertainty_notes:
                    uncertainty_notes.append(warn)

        completed_at = _utc_now()
        duration_ms = max(1, int(round((time.perf_counter() - t0) * 1000)))
        investigation_id = f"INV-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        record = InvestigationRecord(
            id=investigation_id,
            incident_id=incident.id,
            incident_title=incident.title,
            status="completed",
            analysis_mode=analysis_mode,
            analysis_label=analysis_label,
            model_used=model_used,
            fallback_reason=fallback_reason,
            is_simulated_telemetry=incident.is_simulated or any(e.is_simulated for e in evidence_items),
            started_at=started_at,
            completed_at=completed_at,
            duration_ms=duration_ms,
            executive_summary=raw_payload.executive_summary,
            observed_facts=bundle.observed_facts,
            hypotheses=verified_hypotheses,
            alternative_explanations=raw_payload.alternative_explanations,
            uncertainty_notes=uncertainty_notes,
            invalid_evidence_flags=invalid_flags,
            correlation_summary=correlation,
            steps=steps,
            review=EngineerReview(status=ReviewStatus.PENDING),
        )

        self.storage.save_investigation(record)
        return record

    def verify_and_link_hypotheses(
        self,
        raw_payload: RawAIAnalysisPayload,
        evidence_index: dict[str, EvidenceItem],
    ) -> tuple[list[Hypothesis], list[InvalidEvidenceFlag]]:
        """Verify every referenced evidence ID against stored telemetry and reject nonexistent IDs."""
        verified: list[Hypothesis] = []
        flags: list[InvalidEvidenceFlag] = []

        sorted_raw = sorted(raw_payload.hypotheses, key=lambda h: h.confidence_score, reverse=True)
        for idx, raw_hyp in enumerate(sorted_raw, start=1):
            hyp_id = f"HYP-{idx}"
            valid_supporting: list[str] = []
            valid_contradicting: list[str] = []
            rejected_ids: list[str] = []

            for ev_id in dict.fromkeys(raw_hyp.supporting_evidence_ids):
                if ev_id in evidence_index:
                    valid_supporting.append(ev_id)
                else:
                    rejected_ids.append(ev_id)
                    flags.append(
                        InvalidEvidenceFlag(
                            hypothesis_id=hyp_id,
                            invalid_evidence_id=ev_id,
                            field="supporting_evidence_ids",
                            reason="Evidence ID does not exist in incident telemetry and was rejected.",
                        )
                    )

            for ev_id in dict.fromkeys(raw_hyp.contradicting_evidence_ids):
                if ev_id in evidence_index:
                    valid_contradicting.append(ev_id)
                else:
                    rejected_ids.append(ev_id)
                    flags.append(
                        InvalidEvidenceFlag(
                            hypothesis_id=hyp_id,
                            invalid_evidence_id=ev_id,
                            field="contradicting_evidence_ids",
                            reason="Contradicting evidence ID does not exist in incident telemetry and was rejected.",
                        )
                    )

            adjusted_confidence = round(float(raw_hyp.confidence_score), 2)
            rationale = raw_hyp.confidence_rationale
            if rejected_ids:
                penalty = min(0.35, 0.15 * len(rejected_ids))
                adjusted_confidence = round(max(0.05, adjusted_confidence - penalty), 2)
                rationale = (
                    f"{rationale} Confidence reduced after rejecting {len(rejected_ids)} "
                    "nonexistent evidence reference(s)."
                )
            if not valid_supporting and adjusted_confidence > 0.35:
                adjusted_confidence = 0.25
                rationale = (
                    f"{rationale} Capped at low confidence because no verified supporting evidence IDs remain."
                )

            missing_list = list(raw_hyp.missing_evidence)
            if not valid_supporting:
                missing_list.append("Verified telemetry directly supporting this hypothesis")

            verified.append(
                Hypothesis(
                    id=hyp_id,
                    rank=idx,
                    title=raw_hyp.title,
                    explanation=raw_hyp.explanation,
                    affected_service=raw_hyp.affected_service,
                    confidence_score=adjusted_confidence,
                    confidence_label=_confidence_label(adjusted_confidence),
                    confidence_rationale=rationale,
                    supporting_evidence_ids=valid_supporting,
                    contradicting_evidence_ids=valid_contradicting,
                    rejected_evidence_ids=rejected_ids,
                    missing_evidence=list(dict.fromkeys(missing_list)),
                    suggested_diagnostic_steps=raw_hyp.suggested_diagnostic_steps
                    or ["Collect additional read-only telemetry before taking action."],
                )
            )

        # Re-rank if confidence adjustments changed ordering
        verified.sort(key=lambda h: h.confidence_score, reverse=True)
        for new_rank, hyp in enumerate(verified, start=1):
            hyp.rank = new_rank

        return verified, flags

    @staticmethod
    def _build_ai_context(incident: IncidentDetail, bundle, correlation) -> dict:
        return {
            "incident": {
                "id": incident.id,
                "title": incident.title,
                "category": incident.category,
                "severity": incident.severity.value,
                "status": incident.status.value,
                "primary_service": incident.primary_service,
                "affected_services": incident.affected_services,
                "started_at": incident.started_at,
                "detected_at": incident.detected_at,
                "summary": incident.summary,
                "impact_statement": incident.impact_statement,
                "symptoms": incident.symptoms,
                "is_simulated": incident.is_simulated,
            },
            "correlation": correlation.model_dump(),
            "allowed_evidence_ids": list(bundle.evidence_index.keys()),
            "evidence": bundle.sanitized_context_items,
        }
