import type {
  DashboardSummary,
  DemoResetResponse,
  EvidenceItem,
  HealthResponse,
  IncidentDetail,
  IncidentSummary,
  InvestigationRecord,
  ReviewStatus,
  ServiceMapResponse,
  SettingsResponse,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    ...init,
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const errBody = await response.json();
      if (typeof errBody?.detail === "string") {
        detail = errBody.detail;
      } else if (Array.isArray(errBody?.detail)) {
        detail = errBody.detail.map((d: { msg?: string }) => d.msg).join("; ");
      }
    } catch {
      // keep default message
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

function buildQuery(params: Record<string, string | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v && v.trim()) sp.set(k, v.trim());
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

export const api = {
  health: () => request<HealthResponse>("/api/health"),

  metricsSummary: () => request<DashboardSummary>("/api/metrics/summary"),

  listIncidents: (filters?: {
    severity?: string;
    status?: string;
    service?: string;
    search?: string;
  }) => request<IncidentSummary[]>(`/api/incidents${buildQuery(filters || {})}`),

  getIncident: (incidentId: string) =>
    request<IncidentDetail>(`/api/incidents/${encodeURIComponent(incidentId)}`),

  getIncidentEvidence: (
    incidentId: string,
    filters?: { type?: string; service?: string; search?: string }
  ) =>
    request<EvidenceItem[]>(
      `/api/incidents/${encodeURIComponent(incidentId)}/evidence${buildQuery(filters || {})}`
    ),

  listAllEvidence: (filters?: {
    incident_id?: string;
    type?: string;
    service?: string;
    search?: string;
  }) => request<EvidenceItem[]>(`/api/evidence${buildQuery(filters || {})}`),

  listInvestigations: (incidentId?: string) =>
    request<InvestigationRecord[]>(`/api/investigations${buildQuery({ incident_id: incidentId })}`),

  getInvestigation: (investigationId: string) =>
    request<InvestigationRecord>(`/api/investigations/${encodeURIComponent(investigationId)}`),

  createInvestigation: (payload: {
    incident_id: string;
    force_fallback?: boolean;
    requested_by?: string;
  }) =>
    request<InvestigationRecord>("/api/investigations", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  reviewInvestigation: (
    investigationId: string,
    payload: {
      status: Exclude<ReviewStatus, "pending">;
      reviewer: string;
      notes: string;
      confirmed_hypothesis_id?: string | null;
    }
  ) =>
    request<InvestigationRecord>(
      `/api/investigations/${encodeURIComponent(investigationId)}/review`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  getServices: () => request<ServiceMapResponse>("/api/services"),

  getSettings: () => request<SettingsResponse>("/api/settings"),

  resetDemo: () =>
    request<DemoResetResponse>("/api/demo/reset", {
      method: "POST",
    }),
};
