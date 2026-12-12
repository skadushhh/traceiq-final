"""FastAPI REST endpoints for TRACEIQ."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from backend.config import Settings
from backend.engine.investigator import InvestigationEngine
from backend.models.schemas import (
    AnalysisMode,
    DashboardSummary,
    DemoResetResponse,
    EngineerReview,
    EngineerReviewRequest,
    EvidenceItem,
    HealthResponse,
    IncidentDetail,
    IncidentStatus,
    IncidentSummary,
    InvestigationCreateRequest,
    InvestigationRecord,
    ServiceMapResponse,
    SettingsResponse,
    Severity,
    SeverityBucket,
)
from backend.storage.base import StorageRepository
from backend.telemetry.adapters import get_telemetry_statuses
from backend.telemetry.demo_seed import seed_demo_data

router = APIRouter(prefix="/api", tags=["TRACEIQ API"])


def get_storage(request: Request) -> StorageRepository:
    return request.app.state.storage


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_engine(request: Request) -> InvestigationEngine:
    return request.app.state.engine


@router.get("/health", response_model=HealthResponse, summary="Application & dependency health check")
def health_check(
    storage: StorageRepository = Depends(get_storage),
    cfg: Settings = Depends(get_settings),
) -> HealthResponse:
    db_ok = storage.ping()
    mode = AnalysisMode.GEMINI_AI if cfg.gemini_configured else AnalysisMode.DETERMINISTIC_FALLBACK
    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        app=cfg.app_name,
        version=cfg.app_version,
        timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        database_connected=db_ok,
        gemini_configured=cfg.gemini_configured,
        active_analysis_mode=mode,
        read_only_mode=cfg.read_only_mode,
    )


@router.get("/incidents", response_model=list[IncidentSummary], summary="List cloud-native incidents")
def list_incidents(
    severity: Optional[Severity] = Query(default=None, description="Filter by incident severity"),
    status_filter: Optional[IncidentStatus] = Query(default=None, alias="status", description="Filter by status"),
    service: Optional[str] = Query(default=None, description="Filter by primary or affected service"),
    search: Optional[str] = Query(default=None, description="Full-text search across title, summary, services"),
    storage: StorageRepository = Depends(get_storage),
) -> list[IncidentSummary]:
    return storage.list_incidents(
        severity=severity.value if severity else None,
        status=status_filter.value if status_filter else None,
        service=service,
        search=search,
    )


@router.get("/incidents/{incident_id}", response_model=IncidentDetail, summary="Get incident details")
def get_incident(
    incident_id: str,
    storage: StorageRepository = Depends(get_storage),
) -> IncidentDetail:
    incident = storage.get_incident(incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    return incident


@router.get(
    "/incidents/{incident_id}/evidence",
    response_model=list[EvidenceItem],
    summary="Retrieve normalized telemetry evidence for an incident",
)
def get_incident_evidence(
    incident_id: str,
    evidence_type: Optional[str] = Query(default=None, alias="type", description="log, metric, trace, or event"),
    service: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    storage: StorageRepository = Depends(get_storage),
) -> list[EvidenceItem]:
    if storage.get_incident(incident_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    if evidence_type and evidence_type.lower() not in {"log", "metric", "trace", "event"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid evidence type. Allowed values: log, metric, trace, event.",
        )
    return storage.list_evidence(
        incident_id=incident_id,
        evidence_type=evidence_type,
        service=service,
        search=search,
    )


@router.get(
    "/evidence",
    response_model=list[EvidenceItem],
    summary="Search normalized OpenTelemetry evidence across all incidents",
)
def list_all_evidence(
    incident_id: Optional[str] = Query(default=None),
    evidence_type: Optional[str] = Query(default=None, alias="type"),
    service: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    storage: StorageRepository = Depends(get_storage),
) -> list[EvidenceItem]:
    if evidence_type and evidence_type.lower() not in {"log", "metric", "trace", "event"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid evidence type. Allowed values: log, metric, trace, event.",
        )
    return storage.list_evidence(
        incident_id=incident_id,
        evidence_type=evidence_type,
        service=service,
        search=search,
    )


@router.get("/investigations", response_model=list[InvestigationRecord], summary="List stored investigations")
def list_investigations(
    incident_id: Optional[str] = Query(default=None),
    storage: StorageRepository = Depends(get_storage),
) -> list[InvestigationRecord]:
    return storage.list_investigations(incident_id=incident_id)


@router.post(
    "/investigations",
    response_model=InvestigationRecord,
    status_code=status.HTTP_201_CREATED,
    summary="Run a new AI or deterministic root-cause investigation",
)
def create_investigation(
    payload: InvestigationCreateRequest,
    engine: InvestigationEngine = Depends(get_engine),
) -> InvestigationRecord:
    try:
        return engine.run_investigation(
            incident_id=payload.incident_id,
            force_fallback=payload.force_fallback,
            requested_by=payload.requested_by,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get(
    "/investigations/{investigation_id}",
    response_model=InvestigationRecord,
    summary="Retrieve a specific investigation report",
)
def get_investigation(
    investigation_id: str,
    storage: StorageRepository = Depends(get_storage),
) -> InvestigationRecord:
    record = storage.get_investigation(investigation_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation '{investigation_id}' not found.",
        )
    return record


@router.post(
    "/investigations/{investigation_id}/review",
    response_model=InvestigationRecord,
    summary="Record engineer review decision (confirm, reject, or request further investigation)",
)
def review_investigation(
    investigation_id: str,
    payload: EngineerReviewRequest,
    storage: StorageRepository = Depends(get_storage),
) -> InvestigationRecord:
    existing = storage.get_investigation(investigation_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation '{investigation_id}' not found.",
        )

    if payload.confirmed_hypothesis_id:
        valid_hyp_ids = {h.id for h in existing.hypotheses}
        if payload.confirmed_hypothesis_id not in valid_hyp_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=(
                    f"Hypothesis '{payload.confirmed_hypothesis_id}' does not exist in investigation "
                    f"'{investigation_id}'. Valid IDs: {sorted(valid_hyp_ids)}"
                ),
            )

    review = EngineerReview(
        status=payload.status,
        reviewer=payload.reviewer,
        notes=payload.notes.strip() or None,
        confirmed_hypothesis_id=payload.confirmed_hypothesis_id,
        reviewed_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    updated = storage.update_investigation_review(investigation_id, review)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")
    return updated


@router.get("/services", response_model=ServiceMapResponse, summary="Get service topology and health")
def get_services(storage: StorageRepository = Depends(get_storage)) -> ServiceMapResponse:
    services, edges = storage.list_services()
    incidents = storage.list_incidents()

    affected_paths: list[dict] = []
    for inc in incidents:
        if inc.status in {IncidentStatus.ACTIVE, IncidentStatus.INVESTIGATING}:
            affected_paths.append(
                {
                    "incident_id": inc.id,
                    "incident_title": inc.title,
                    "severity": inc.severity.value,
                    "primary_service": inc.primary_service,
                    "affected_services": inc.affected_services,
                }
            )

    is_sim = any(s.is_simulated for s in services) or not services
    return ServiceMapResponse(
        is_simulated=is_sim,
        topology_label=(
            "Simulated Cloud-Native Microservices Topology (Demo Telemetry)"
            if is_sim
            else "Live Discovered Service Topology"
        ),
        services=services,
        edges=edges,
        affected_paths=affected_paths,
    )


@router.get("/metrics/summary", response_model=DashboardSummary, summary="Get overview dashboard metrics")
def get_metrics_summary(storage: StorageRepository = Depends(get_storage)) -> DashboardSummary:
    incidents = storage.list_incidents()
    investigations = storage.list_investigations()
    services, _ = storage.list_services()

    active_count = sum(
        1 for inc in incidents if inc.status in {IncidentStatus.ACTIVE, IncidentStatus.INVESTIGATING}
    )

    completed_invs = [inv for inv in investigations if inv.status == "completed" and inv.duration_ms >= 0]
    avg_duration: Optional[float] = None
    if completed_invs:
        avg_duration = round(sum(inv.duration_ms for inv in completed_invs) / len(completed_invs), 1)

    sev_counts = {sev: 0 for sev in Severity}
    for inc in incidents:
        sev_counts[inc.severity] = sev_counts.get(inc.severity, 0) + 1
    severity_distribution = [
        SeverityBucket(severity=sev, count=sev_counts[sev])
        for sev in (Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW)
    ]

    health_overview = {"healthy": 0, "degraded": 0, "critical": 0}
    for svc in services:
        health_overview[svc.health.value] = health_overview.get(svc.health.value, 0) + 1

    recent_investigations = [
        {
            "id": inv.id,
            "incident_id": inv.incident_id,
            "incident_title": inv.incident_title,
            "analysis_mode": inv.analysis_mode.value,
            "model_used": inv.model_used,
            "duration_ms": inv.duration_ms,
            "completed_at": inv.completed_at,
            "review_status": inv.review.status.value,
            "top_hypothesis": inv.hypotheses[0].title if inv.hypotheses else None,
            "top_confidence": inv.hypotheses[0].confidence_score if inv.hypotheses else None,
        }
        for inv in investigations[:5]
    ]

    return DashboardSummary(
        total_incidents=len(incidents),
        active_incidents=active_count,
        investigations_completed=len(completed_invs),
        average_investigation_duration_ms=avg_duration,
        severity_distribution=severity_distribution,
        service_health_overview=health_overview,
        recent_incidents=incidents[:6],
        recent_investigations=recent_investigations,
        is_simulated_telemetry=any(inc.is_simulated for inc in incidents) or True,
    )


@router.get("/settings", response_model=SettingsResponse, summary="Get Gemini, telemetry, and safety settings")
def get_app_settings(
    storage: StorageRepository = Depends(get_storage),
    cfg: Settings = Depends(get_settings),
) -> SettingsResponse:
    db_ok = storage.ping()
    mode = AnalysisMode.GEMINI_AI if cfg.gemini_configured else AnalysisMode.DETERMINISTIC_FALLBACK
    return SettingsResponse(
        app_name=cfg.app_name,
        app_title=cfg.app_title,
        app_version=cfg.app_version,
        challenge_tag=cfg.challenge_tag,
        gemini_configured=cfg.gemini_configured,
        gemini_model=cfg.gemini_model,
        gemini_timeout_seconds=cfg.gemini_timeout_seconds,
        gemini_max_retries=cfg.gemini_max_retries,
        active_analysis_mode=mode,
        storage_backend="SQLite (modular repository ready for PostgreSQL)",
        database_path=cfg.db_path,
        read_only_mode=cfg.read_only_mode,
        automated_remediation_enabled=cfg.automated_remediation_enabled,
        telemetry_integrations=get_telemetry_statuses(cfg),
        health_status="healthy" if db_ok else "degraded",
    )


@router.post("/demo/reset", response_model=DemoResetResponse, summary="Reset local SQLite store to demo scenarios")
def reset_demo_data(storage: StorageRepository = Depends(get_storage)) -> DemoResetResponse:
    counts = seed_demo_data(storage, reset=True)
    return DemoResetResponse(
        status="reset_complete",
        message="Reproducible simulated demo incidents, telemetry, topology, and baseline payment investigation restored.",
        incidents_seeded=counts["incidents"],
        evidence_seeded=counts["evidence"],
        investigations_seeded=counts["investigations"],
        services_seeded=counts["services"],
    )
