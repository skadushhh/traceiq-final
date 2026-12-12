"""Evidence processor: normalizes telemetry, extracts observed facts, and redacts secrets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.models.schemas import EvidenceItem, EvidenceType
from backend.telemetry.redactor import SecretRedactor


@dataclass
class ProcessedEvidenceBundle:
    items: list[EvidenceItem]
    evidence_index: dict[str, EvidenceItem]
    sanitized_context_items: list[dict[str, Any]]
    observed_facts: list[str]
    counts_by_type: dict[str, int]
    redacted_fields_count: int


class EvidenceProcessor:
    """Normalizes raw evidence into indexed facts and redacted LLM context."""

    def process(self, items: list[EvidenceItem]) -> ProcessedEvidenceBundle:
        sorted_items = sorted(items, key=lambda x: (x.timestamp, x.id))
        index: dict[str, EvidenceItem] = {item.id: item for item in sorted_items}
        counts = {
            EvidenceType.LOG.value: 0,
            EvidenceType.METRIC.value: 0,
            EvidenceType.TRACE.value: 0,
            EvidenceType.EVENT.value: 0,
        }
        sanitized_items: list[dict[str, Any]] = []
        observed_facts: list[str] = []
        redacted_total = 0

        for item in sorted_items:
            counts[item.evidence_type.value] = counts.get(item.evidence_type.value, 0) + 1

            clean_summary, n1 = SecretRedactor.redact_string(item.summary)
            clean_title, n2 = SecretRedactor.redact_string(item.title)
            clean_attrs, n3 = SecretRedactor.redact_value(item.attributes)
            redacted_total += n1 + n2 + n3

            compact_entry: dict[str, Any] = {
                "id": item.id,
                "type": item.evidence_type.value,
                "timestamp": item.timestamp,
                "service": item.service,
                "severity": item.severity,
                "title": clean_title,
                "summary": clean_summary,
                "is_simulated": item.is_simulated,
            }
            if item.metric_name is not None:
                compact_entry["metric"] = {
                    "name": item.metric_name,
                    "value": item.metric_value,
                    "unit": item.metric_unit,
                    "baseline": item.baseline_value,
                }
            if item.trace_id is not None:
                compact_entry["trace"] = {
                    "trace_id": item.trace_id,
                    "span_id": item.span_id,
                    "parent_span_id": item.parent_span_id,
                    "duration_ms": item.duration_ms,
                }
            if clean_attrs:
                compact_entry["attributes"] = clean_attrs
            sanitized_items.append(compact_entry)

            # Build explicit observed fact statement (strictly grounded in telemetry)
            if item.evidence_type == EvidenceType.METRIC and item.metric_name:
                baseline_note = (
                    f" vs baseline {item.baseline_value}{item.metric_unit or ''}"
                    if item.baseline_value is not None
                    else ""
                )
                observed_facts.append(
                    f"[{item.id}] ({item.service}) Metric `{item.metric_name}` recorded "
                    f"{item.metric_value}{item.metric_unit or ''}{baseline_note} at {item.timestamp}."
                )
            elif item.evidence_type == EvidenceType.TRACE and item.duration_ms is not None:
                observed_facts.append(
                    f"[{item.id}] ({item.service}) Trace span `{clean_title}` lasted "
                    f"{item.duration_ms}ms (trace {item.trace_id}) at {item.timestamp}."
                )
            else:
                observed_facts.append(
                    f"[{item.id}] ({item.service}) {item.evidence_type.value.upper()} [{item.severity}]: "
                    f"{clean_summary} ({item.timestamp})."
                )

        return ProcessedEvidenceBundle(
            items=sorted_items,
            evidence_index=index,
            sanitized_context_items=sanitized_items,
            observed_facts=observed_facts,
            counts_by_type=counts,
            redacted_fields_count=redacted_total,
        )
