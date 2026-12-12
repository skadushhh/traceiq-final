"""Correlation engine: computes time windows, dependency propagation paths, and anomaly highlights."""

from __future__ import annotations

from collections import deque

from backend.engine.evidence_processor import ProcessedEvidenceBundle
from backend.models.schemas import (
    CorrelationSummary,
    EvidenceType,
    IncidentDetail,
    ServiceEdge,
)


class CorrelationEngine:
    """Correlates normalized telemetry with service dependency topology."""

    def correlate(
        self,
        incident: IncidentDetail,
        bundle: ProcessedEvidenceBundle,
        edges: list[ServiceEdge],
    ) -> CorrelationSummary:
        timestamps = [item.timestamp for item in bundle.items if item.timestamp]
        window_start = min(timestamps) if timestamps else incident.started_at
        window_end = max(timestamps) if timestamps else incident.detected_at

        observed_services = {incident.primary_service, *incident.affected_services}
        for item in bundle.items:
            observed_services.add(item.service)

        adjacency: dict[str, list[str]] = {}
        reverse_adj: dict[str, list[str]] = {}
        for edge in edges:
            adjacency.setdefault(edge.source, []).append(edge.target)
            reverse_adj.setdefault(edge.target, []).append(edge.source)

        dependency_paths = self._find_relevant_paths(
            primary_service=incident.primary_service,
            affected_services=observed_services,
            adjacency=adjacency,
            reverse_adj=reverse_adj,
        )

        anomalies: list[str] = []
        for item in bundle.items:
            if item.evidence_type == EvidenceType.METRIC and item.metric_value is not None:
                if item.baseline_value is not None and item.baseline_value > 0:
                    ratio = item.metric_value / item.baseline_value
                    if ratio >= 2.0:
                        anomalies.append(
                            f"{item.service}: `{item.metric_name}` spiked {ratio:.1f}x above baseline "
                            f"({item.metric_value}{item.metric_unit or ''} vs {item.baseline_value}{item.metric_unit or ''}) [{item.id}]"
                        )
                elif item.severity.upper() in {"CRITICAL", "ERROR", "WARN"}:
                    anomalies.append(f"{item.service}: {item.title} [{item.id}]")
            elif item.evidence_type == EvidenceType.TRACE and (item.duration_ms or 0) >= 800:
                anomalies.append(
                    f"{item.service}: slow span `{item.title}` took {item.duration_ms}ms [{item.id}]"
                )
            elif item.severity.upper() in {"CRITICAL", "ERROR"}:
                anomalies.append(f"{item.service}: {item.title} [{item.id}]")

        warnings: list[str] = []
        telemetry_complete = True
        for signal in ("log", "metric", "trace", "event"):
            if bundle.counts_by_type.get(signal, 0) == 0:
                telemetry_complete = False
                warnings.append(f"No {signal} telemetry available for incident {incident.id}.")
        if not bundle.items:
            telemetry_complete = False
            warnings.append("Zero telemetry records found; hypotheses cannot be strongly verified.")

        return CorrelationSummary(
            incident_id=incident.id,
            time_window_start=window_start,
            time_window_end=window_end,
            primary_service=incident.primary_service,
            affected_services=sorted(observed_services),
            dependency_paths=dependency_paths,
            evidence_counts=bundle.counts_by_type,
            key_anomalies=anomalies[:8],
            redacted_fields_count=bundle.redacted_fields_count,
            telemetry_complete=telemetry_complete,
            warnings=warnings,
        )

    def _find_relevant_paths(
        self,
        primary_service: str,
        affected_services: set[str],
        adjacency: dict[str, list[str]],
        reverse_adj: dict[str, list[str]],
    ) -> list[list[str]]:
        paths: list[list[str]] = []

        # Upstream entrypoints reaching primary_service
        queue: deque[list[str]] = deque([[primary_service]])
        while queue and len(paths) < 6:
            current = queue.popleft()
            head = current[0]
            callers = [c for c in reverse_adj.get(head, []) if c not in current]
            if not callers and len(current) > 1:
                paths.append(current)
            for caller in callers:
                if caller in affected_services or len(current) <= 2:
                    queue.append([caller, *current])

        # Downstream dependencies from primary_service
        d_queue: deque[list[str]] = deque([[primary_service]])
        while d_queue and len(paths) < 10:
            current = d_queue.popleft()
            tail = current[-1]
            callees = [c for c in adjacency.get(tail, []) if c not in current]
            if not callees and len(current) > 1:
                paths.append(current)
            for callee in callees:
                if callee in affected_services or len(current) <= 2:
                    d_queue.append([*current, callee])

        # Deduplicate while preserving order
        unique_paths: list[list[str]] = []
        seen: set[tuple[str, ...]] = set()
        for path in paths:
            key = tuple(path)
            if key not in seen:
                seen.add(key)
                unique_paths.append(path)
        return unique_paths[:6]
