export type Severity = "critical" | "high" | "medium" | "low";
export type IncidentStatus = "active" | "investigating" | "mitigated" | "resolved";
export type EvidenceType = "log" | "metric" | "trace" | "event";
export type AnalysisMode = "gemini_ai" | "deterministic_fallback";
export type ReviewStatus = "pending" | "confirmed" | "rejected" | "further_investigation";
export type ServiceHealthStatus = "healthy" | "degraded" | "critical";

export interface EvidenceItem {
  id: string;
  incident_id: string;
  evidence_type: EvidenceType;
  timestamp: string;
  service: string;
  severity: string;
  title: string;
  summary: string;
  source: string;
  is_simulated: boolean;
  trace_id?: string | null;
  span_id?: string | null;
  parent_span_id?: string | null;
  duration_ms?: number | null;
  metric_name?: string | null;
  metric_value?: number | null;
  metric_unit?: string | null;
  baseline_value?: number | null;
  otel_resource: Record<string, string>;
  attributes: Record<string, unknown>;
  linked_hypothesis_ids: string[];
}

export interface TimelineEntry {
  timestamp: string;
  service: string;
  title: string;
  description: string;
  kind: string;
  evidence_id?: string | null;
}

export interface IncidentSummary {
  id: string;
  title: string;
  category: string;
  severity: Severity;
  status: IncidentStatus;
  primary_service: string;
  affected_services: string[];
  started_at: string;
  detected_at: string;
  resolved_at?: string | null;
  summary: string;
  environment: string;
  is_simulated: boolean;
  evidence_count: number;
  investigation_count: number;
  latest_review_status?: ReviewStatus | null;
}

export interface IncidentDetail extends IncidentSummary {
  impact_statement: string;
  symptoms: string[];
  timeline: TimelineEntry[];
  evidence_breakdown: Record<string, number>;
}

export interface CorrelationSummary {
  incident_id: string;
  time_window_start?: string | null;
  time_window_end?: string | null;
  primary_service: string;
  affected_services: string[];
  dependency_paths: string[][];
  evidence_counts: Record<string, number>;
  key_anomalies: string[];
  redacted_fields_count: number;
  telemetry_complete: boolean;
  warnings: string[];
}

export interface InvalidEvidenceFlag {
  hypothesis_id: string;
  invalid_evidence_id: string;
  field: string;
  reason: string;
}

export interface Hypothesis {
  id: string;
  rank: number;
  title: string;
  explanation: string;
  affected_service: string;
  confidence_score: number;
  confidence_label: string;
  confidence_rationale: string;
  confidence_disclaimer: string;
  supporting_evidence_ids: string[];
  contradicting_evidence_ids: string[];
  rejected_evidence_ids: string[];
  missing_evidence: string[];
  suggested_diagnostic_steps: string[];
}

export interface InvestigationStep {
  step: string;
  status: string;
  detail: string;
  timestamp: string;
}

export interface EngineerReview {
  status: ReviewStatus;
  reviewer?: string | null;
  notes?: string | null;
  confirmed_hypothesis_id?: string | null;
  reviewed_at?: string | null;
}

export interface InvestigationRecord {
  id: string;
  incident_id: string;
  incident_title: string;
  status: string;
  analysis_mode: AnalysisMode;
  analysis_label: string;
  model_used: string;
  fallback_reason?: string | null;
  is_simulated_telemetry: boolean;
  started_at: string;
  completed_at: string;
  duration_ms: number;
  executive_summary: string;
  observed_facts: string[];
  hypotheses: Hypothesis[];
  alternative_explanations: string[];
  uncertainty_notes: string[];
  invalid_evidence_flags: InvalidEvidenceFlag[];
  correlation_summary: CorrelationSummary;
  steps: InvestigationStep[];
  review: EngineerReview;
  human_control_notice: string;
}

export interface ServiceNode {
  name: string;
  tier: string;
  team: string;
  runtime: string;
  health: ServiceHealthStatus;
  active_incident_ids: string[];
  latency_p99_ms: number;
  error_rate_pct: number;
  cpu_pct: number;
  memory_pct: number;
  is_simulated: boolean;
}

export interface ServiceEdge {
  source: string;
  target: string;
  protocol: string;
  criticality: string;
  degraded: boolean;
  is_simulated: boolean;
}

export interface AffectedPath {
  incident_id: string;
  incident_title: string;
  severity: Severity;
  primary_service: string;
  affected_services: string[];
}

export interface ServiceMapResponse {
  is_simulated: boolean;
  topology_label: string;
  services: ServiceNode[];
  edges: ServiceEdge[];
  affected_paths: AffectedPath[];
}

export interface DashboardSummary {
  total_incidents: number;
  active_incidents: number;
  investigations_completed: number;
  average_investigation_duration_ms: number | null;
  severity_distribution: { severity: Severity; count: number }[];
  service_health_overview: { healthy: number; degraded: number; critical: number };
  recent_incidents: IncidentSummary[];
  recent_investigations: {
    id: string;
    incident_id: string;
    incident_title: string;
    analysis_mode: AnalysisMode;
    model_used: string;
    duration_ms: number;
    completed_at: string;
    review_status: ReviewStatus;
    top_hypothesis: string | null;
    top_confidence: number | null;
  }[];
  is_simulated_telemetry: boolean;
}

export interface TelemetryIntegrationStatus {
  name: string;
  adapter_implemented: boolean;
  connected: boolean;
  configured_endpoint?: string | null;
  mode: string;
  detail: string;
}

export interface SettingsResponse {
  app_name: string;
  app_title: string;
  app_version: string;
  challenge_tag: string;
  gemini_configured: boolean;
  gemini_model: string;
  gemini_timeout_seconds: number;
  gemini_max_retries: number;
  active_analysis_mode: AnalysisMode;
  storage_backend: string;
  database_path: string;
  read_only_mode: boolean;
  automated_remediation_enabled: boolean;
  telemetry_integrations: TelemetryIntegrationStatus[];
  health_status: string;
}

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  timestamp: string;
  database_connected: boolean;
  gemini_configured: boolean;
  active_analysis_mode: AnalysisMode;
  read_only_mode: boolean;
}

export interface DemoResetResponse {
  status: string;
  message: string;
  incidents_seeded: number;
  evidence_seeded: number;
  investigations_seeded: number;
  services_seeded: number;
}
