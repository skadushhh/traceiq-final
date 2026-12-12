"""OpenTelemetry-compatible telemetry adapters for Prometheus and Jaeger.

These adapters implement real read-only HTTP query interfaces when PROMETHEUS_URL
or JAEGER_URL are configured, and honestly report disconnected/simulated mode when
external systems are not connected.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

import httpx

from backend.config import Settings
from backend.models.schemas import EvidenceItem, EvidenceType, TelemetryIntegrationStatus


class TelemetryAdapter(ABC):
    name: str

    @abstractmethod
    def status(self) -> TelemetryIntegrationStatus:
        """Report honest connectivity and configuration state."""


class PrometheusAdapter(TelemetryAdapter):
    """Read-only Prometheus HTTP API v1 adapter (range & instant queries)."""

    name = "Prometheus Metrics"

    def __init__(self, base_url: str, timeout_seconds: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/") if base_url else ""
        self.timeout_seconds = timeout_seconds

    def status(self) -> TelemetryIntegrationStatus:
        if not self.base_url:
            return TelemetryIntegrationStatus(
                name=self.name,
                adapter_implemented=True,
                connected=False,
                configured_endpoint=None,
                mode="simulated_demo",
                detail="PROMETHEUS_URL not configured. Using clearly labeled simulated OTel demo metrics.",
            )
        return TelemetryIntegrationStatus(
            name=self.name,
            adapter_implemented=True,
            connected=False,
            configured_endpoint=self.base_url,
            mode="configured_unverified",
            detail="Endpoint configured; live health check runs on demand in read-only mode.",
        )

    def fetch_instant_metric(self, incident_id: str, service: str, promql: str) -> list[EvidenceItem]:
        """Read-only Prometheus instant query normalized into OTel-compatible EvidenceItem."""
        if not self.base_url:
            return []
        url = f"{self.base_url}/api/v1/query"
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.get(url, params={"query": promql})
            response.raise_for_status()
            payload = response.json()

        items: list[EvidenceItem] = []
        for idx, sample in enumerate(payload.get("data", {}).get("result", [])):
            metric_labels = sample.get("metric", {})
            ts, raw_val = sample.get("value", [0, "0"])
            items.append(
                EvidenceItem(
                    id=f"PROM-{incident_id}-{idx + 1}",
                    incident_id=incident_id,
                    evidence_type=EvidenceType.METRIC,
                    timestamp=str(ts),
                    service=metric_labels.get("service", service),
                    severity="INFO",
                    title=f"Prometheus query: {promql}",
                    summary=f"Observed live Prometheus value {raw_val} for {promql}",
                    source=f"prometheus:{self.base_url}",
                    is_simulated=False,
                    metric_name=metric_labels.get("__name__", promql),
                    metric_value=float(raw_val),
                    otel_resource={"service.name": metric_labels.get("service", service)},
                    attributes={"promql": promql, "labels": metric_labels},
                )
            )
        return items


class JaegerAdapter(TelemetryAdapter):
    """Read-only Jaeger Query API adapter for distributed traces."""

    name = "Jaeger Distributed Tracing"

    def __init__(self, base_url: str, timeout_seconds: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/") if base_url else ""
        self.timeout_seconds = timeout_seconds

    def status(self) -> TelemetryIntegrationStatus:
        if not self.base_url:
            return TelemetryIntegrationStatus(
                name=self.name,
                adapter_implemented=True,
                connected=False,
                configured_endpoint=None,
                mode="simulated_demo",
                detail="JAEGER_URL not configured. Using clearly labeled simulated distributed trace spans.",
            )
        return TelemetryIntegrationStatus(
            name=self.name,
            adapter_implemented=True,
            connected=False,
            configured_endpoint=self.base_url,
            mode="configured_unverified",
            detail="Endpoint configured; live read-only trace retrieval available on demand.",
        )

    def fetch_service_traces(self, incident_id: str, service: str, limit: int = 10) -> list[EvidenceItem]:
        if not self.base_url:
            return []
        url = f"{self.base_url}/api/traces"
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.get(url, params={"service": service, "limit": limit})
            response.raise_for_status()
            payload = response.json()

        items: list[EvidenceItem] = []
        for t_idx, trace in enumerate(payload.get("data", [])):
            trace_id = trace.get("traceID", f"trace-{t_idx}")
            for s_idx, span in enumerate(trace.get("spans", [])[:5]):
                duration_ms = round(float(span.get("duration", 0)) / 1000.0, 2)
                items.append(
                    EvidenceItem(
                        id=f"JGR-{incident_id}-{t_idx + 1}-{s_idx + 1}",
                        incident_id=incident_id,
                        evidence_type=EvidenceType.TRACE,
                        timestamp=str(span.get("startTime", "")),
                        service=service,
                        severity="WARN" if duration_ms > 500 else "INFO",
                        title=span.get("operationName", "span"),
                        summary=f"Live Jaeger span {span.get('operationName')} took {duration_ms}ms",
                        source=f"jaeger:{self.base_url}",
                        is_simulated=False,
                        trace_id=trace_id,
                        span_id=span.get("spanID"),
                        duration_ms=duration_ms,
                        otel_resource={"service.name": service},
                        attributes={"tags": span.get("tags", [])},
                    )
                )
        return items


class OpenTelemetryCollectorAdapter(TelemetryAdapter):
    """OpenTelemetry OTLP collector status representation."""

    name = "OpenTelemetry Collector (OTLP)"

    def __init__(self, endpoint: str) -> None:
        self.endpoint = endpoint.strip() if endpoint else ""

    def status(self) -> TelemetryIntegrationStatus:
        if not self.endpoint:
            return TelemetryIntegrationStatus(
                name=self.name,
                adapter_implemented=True,
                connected=False,
                configured_endpoint=None,
                mode="simulated_demo",
                detail="OTEL_EXPORTER_OTLP_ENDPOINT not configured. Local SQLite demo store uses OTel-compatible schemas.",
            )
        return TelemetryIntegrationStatus(
            name=self.name,
            adapter_implemented=True,
            connected=False,
            configured_endpoint=self.endpoint,
            mode="configured_unverified",
            detail="OTLP endpoint configured; ingest pipeline runs read-only.",
        )


def get_telemetry_statuses(cfg: Settings) -> list[TelemetryIntegrationStatus]:
    return [
        OpenTelemetryCollectorAdapter(cfg.otel_endpoint).status(),
        PrometheusAdapter(cfg.prometheus_url).status(),
        JaegerAdapter(cfg.jaeger_url).status(),
    ]
