"""Strict Pydantic v2 schemas for TRACEIQ telemetry, incidents, and investigations."""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class IncidentStatus(str, Enum):
    ACTIVE = "active"
    INVESTIGATING = "investigating"
    MITIGATED = "mitigated"
    RESOLVED = "resolved"


class EvidenceType(str, Enum):
    LOG = "log"
    METRIC = "metric"
    TRACE = "trace"
    EVENT = "event"


class AnalysisMode(str, Enum):
    GEMINI_AI = "gemini_ai"
    DETERMINISTIC_FALLBACK = "deterministic_fallback"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    FURTHER_INVESTIGATION = "further_investigation"


class ServiceHealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"


class EvidenceItem(BaseModel):
    """OpenTelemetry-compatible normalized evidence record."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=3, description="Unique immutable evidence identifier")
    incident_id: str
    evidence_type: EvidenceType
    timestamp: str = Field(..., description="ISO-8601 UTC timestamp")
    service: str
    severity: str = Field(default="INFO", description="Log/event level or anomaly level")
    title: str
    summary: str
    source: str = Field(default="simulated-otel-collector")
    is_simulated: bool = Field(default=True, description="Explicit flag for simulated demo telemetry")
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    parent_span_id: Optional[str] = None
    duration_ms: Optional[float] = None
    metric_name: Optional[str] = None
    metric_value: Optional[float] = None
    metric_unit: Optional[str] = None
    baseline_value: Optional[float] = None
    otel_resource: dict[str, str] = Field(default_factory=dict)
    attributes: dict[str, Any] = Field(default_factory=dict)
    linked_hypothesis_ids: list[str] = Field(default_factory=list)


class TimelineEntry(BaseModel):
    timestamp: str
    service: str
    title: str
    description: str
    kind: str
    evidence_id: Optional[str] = None


class IncidentSummary(BaseModel):
    id: str
    title: str
    category: str
    severity: Severity
    status: IncidentStatus
    primary_service: str
    affected_services: list[str]
    started_at: str
    detected_at: str
    resolved_at: Optional[str] = None
    summary: str
    environment: str = "production-demo"
    is_simulated: bool = True
    evidence_count: int = 0
    investigation_count: int = 0
    latest_review_status: Optional[ReviewStatus] = None


class IncidentDetail(IncidentSummary):
    impact_statement: str
    symptoms: list[str]
    timeline: list[TimelineEntry]
    evidence_breakdown: dict[str, int]


class CorrelationSummary(BaseModel):
    incident_id: str
    time_window_start: Optional[str] = None
    time_window_end: Optional[str] = None
    primary_service: str
    affected_services: list[str]
    dependency_paths: list[list[str]]
    evidence_counts: dict[str, int]
    key_anomalies: list[str]
    redacted_fields_count: int = 0
    telemetry_complete: bool = True
    warnings: list[str] = Field(default_factory=list)


class RawHypothesisOutput(BaseModel):
    """Schema expected from Gemini or fallback engine before evidence verification."""

    model_config = ConfigDict(extra="ignore")

    title: str = Field(..., min_length=3, max_length=200)
    explanation: str = Field(..., min_length=10, max_length=2000)
    affected_service: str = Field(..., min_length=1, max_length=120)
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    confidence_rationale: str = Field(
        default="Investigative confidence estimate based on correlated telemetry signals.",
        max_length=800,
    )
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    suggested_diagnostic_steps: list[str] = Field(default_factory=list)


class RawAIAnalysisPayload(BaseModel):
    """Top-level structured payload expected from Gemini."""

    model_config = ConfigDict(extra="ignore")

    executive_summary: str = Field(..., min_length=10, max_length=2000)
    hypotheses: list[RawHypothesisOutput] = Field(..., min_length=1, max_length=6)
    alternative_explanations: list[str] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)


class InvalidEvidenceFlag(BaseModel):
    hypothesis_id: str
    invalid_evidence_id: str
    field: str
    reason: str


class Hypothesis(BaseModel):
    """Verified hypothesis stored and displayed to engineers."""

    id: str
    rank: int = Field(..., ge=1)
    title: str
    explanation: str
    affected_service: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    confidence_label: str = Field(..., description="Low / Moderate / High investigative estimate")
    confidence_rationale: str
    confidence_disclaimer: str = (
        "Confidence score is an investigative estimate derived from available telemetry, "
        "not a statistical probability guarantee."
    )
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    rejected_evidence_ids: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    suggested_diagnostic_steps: list[str] = Field(default_factory=list)


class InvestigationStep(BaseModel):
    step: str
    status: str
    detail: str
    timestamp: str


class EngineerReview(BaseModel):
    status: ReviewStatus = ReviewStatus.PENDING
    reviewer: Optional[str] = None
    notes: Optional[str] = None
    confirmed_hypothesis_id: Optional[str] = None
    reviewed_at: Optional[str] = None


class InvestigationRecord(BaseModel):
    id: str
    incident_id: str
    incident_title: str
    status: str = "completed"
    analysis_mode: AnalysisMode
    analysis_label: str
    model_used: str
    fallback_reason: Optional[str] = None
    is_simulated_telemetry: bool = True
    started_at: str
    completed_at: str
    duration_ms: int = Field(..., ge=0)
    executive_summary: str
    observed_facts: list[str] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    alternative_explanations: list[str] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)
    invalid_evidence_flags: list[InvalidEvidenceFlag] = Field(default_factory=list)
    correlation_summary: CorrelationSummary
    steps: list[InvestigationStep] = Field(default_factory=list)
    review: EngineerReview = Field(default_factory=EngineerReview)
    human_control_notice: str = (
        "Read-only investigation. No automated production changes, restarts, or deployments "
        "were performed. Engineer verification is required before taking any remediation action."
    )


class InvestigationCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    incident_id: str = Field(..., min_length=3, max_length=64)
    force_fallback: bool = Field(
        default=False,
        description="Optional override to run deterministic rule-based analysis even when Gemini is configured",
    )
    requested_by: str = Field(default="oncall-sre", min_length=1, max_length=80)

    @field_validator("incident_id")
    @classmethod
    def strip_incident_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("incident_id cannot be empty")
        return cleaned


class EngineerReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ReviewStatus = Field(..., description="confirmed, rejected, or further_investigation")
    reviewer: str = Field(..., min_length=1, max_length=80)
    notes: str = Field(default="", max_length=2000)
    confirmed_hypothesis_id: Optional[str] = Field(default=None, max_length=64)

    @field_validator("status")
    @classmethod
    def disallow_pending(cls, value: ReviewStatus) -> ReviewStatus:
        if value == ReviewStatus.PENDING:
            raise ValueError("Review status must be confirmed, rejected, or further_investigation")
        return value

    @field_validator("reviewer")
    @classmethod
    def strip_reviewer(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reviewer cannot be blank")
        return cleaned


class ServiceNode(BaseModel):
    name: str
    tier: str
    team: str
    runtime: str
    health: ServiceHealthStatus
    active_incident_ids: list[str] = Field(default_factory=list)
    latency_p99_ms: float
    error_rate_pct: float
    cpu_pct: float
    memory_pct: float
    is_simulated: bool = True


class ServiceEdge(BaseModel):
    source: str
    target: str
    protocol: str
    criticality: str
    degraded: bool = False
    is_simulated: bool = True


class ServiceMapResponse(BaseModel):
    is_simulated: bool = True
    topology_label: str = "Simulated Cloud-Native Microservices Topology (Demo Telemetry)"
    services: list[ServiceNode]
    edges: list[ServiceEdge]
    affected_paths: list[dict[str, Any]]


class SeverityBucket(BaseModel):
    severity: Severity
    count: int


class DashboardSummary(BaseModel):
    total_incidents: int
    active_incidents: int
    investigations_completed: int
    average_investigation_duration_ms: Optional[float] = Field(
        default=None,
        description="Calculated strictly from stored completed investigations; null when none exist.",
    )
    severity_distribution: list[SeverityBucket]
    service_health_overview: dict[str, int]
    recent_incidents: list[IncidentSummary]
    recent_investigations: list[dict[str, Any]]
    is_simulated_telemetry: bool = True


class TelemetryIntegrationStatus(BaseModel):
    name: str
    adapter_implemented: bool = True
    connected: bool
    configured_endpoint: Optional[str] = None
    mode: str
    detail: str


class SettingsResponse(BaseModel):
    app_name: str
    app_title: str
    app_version: str
    challenge_tag: str
    gemini_configured: bool
    gemini_model: str
    gemini_timeout_seconds: int
    gemini_max_retries: int
    active_analysis_mode: AnalysisMode
    storage_backend: str
    database_path: str
    read_only_mode: bool
    automated_remediation_enabled: bool
    telemetry_integrations: list[TelemetryIntegrationStatus]
    health_status: str


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    timestamp: str
    database_connected: bool
    gemini_configured: bool
    active_analysis_mode: AnalysisMode
    read_only_mode: bool


class DemoResetResponse(BaseModel):
    status: str
    message: str
    incidents_seeded: int
    evidence_seeded: int
    investigations_seeded: int
    services_seeded: int
