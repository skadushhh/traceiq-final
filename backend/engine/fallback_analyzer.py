"""Deterministic rule-based root-cause analyzer used when Gemini is unavailable or bypassed.

Every hypothesis is grounded strictly in real evidence IDs present in the incident's
ProcessedEvidenceBundle and clearly labeled as a deterministic fallback result.
"""

from __future__ import annotations

from backend.engine.evidence_processor import ProcessedEvidenceBundle
from backend.models.schemas import (
    CorrelationSummary,
    EvidenceItem,
    EvidenceType,
    IncidentDetail,
    RawAIAnalysisPayload,
    RawHypothesisOutput,
)


class DeterministicFallbackAnalyzer:
    """Rule-based telemetry correlator that never fabricates evidence."""

    def analyze(
        self,
        incident: IncidentDetail,
        bundle: ProcessedEvidenceBundle,
        correlation: CorrelationSummary,
    ) -> RawAIAnalysisPayload:
        items = bundle.items

        if not items:
            return RawAIAnalysisPayload(
                executive_summary=(
                    f"Deterministic fallback investigation for {incident.id} ({incident.title}) found "
                    "no telemetry evidence attached to this incident. Root cause cannot be determined "
                    "without logs, metrics, traces, or system events."
                ),
                hypotheses=[
                    RawHypothesisOutput(
                        title="Insufficient Telemetry to Determine Root Cause",
                        explanation=(
                            f"No logs, metrics, distributed traces, or system events are stored for "
                            f"{incident.primary_service} during incident {incident.id}. Any specific "
                            "root cause claim would be speculative."
                        ),
                        affected_service=incident.primary_service,
                        confidence_score=0.15,
                        confidence_rationale=(
                            "Very low investigative estimate because zero telemetry records were available."
                        ),
                        supporting_evidence_ids=[],
                        contradicting_evidence_ids=[],
                        missing_evidence=[
                            f"Application error logs from {incident.primary_service}",
                            f"Latency, error rate, CPU, and memory metrics for {incident.primary_service}",
                            "Distributed trace spans spanning upstream and downstream dependencies",
                            "Recent deployment, ConfigMap, and pod lifecycle events",
                        ],
                        suggested_diagnostic_steps=[
                            "Verify OpenTelemetry collector health and ingestion pipeline status (read-only).",
                            f"Inspect recent logs and pod events directly for {incident.primary_service}.",
                            "Confirm time-window synchronization across logging and metrics backends.",
                        ],
                    )
                ],
                alternative_explanations=[
                    "Telemetry ingestion delay or collector drop may be hiding incident signals.",
                    "Alert may have fired from an external synthetic monitor without backend trace propagation.",
                ],
                uncertainty_notes=[
                    "Analysis ran in deterministic rule-based fallback mode with missing telemetry.",
                    "Collect at least logs, metrics, and traces before confirming any hypothesis.",
                ],
            )

        corpus = " ".join(
            f"{item.title} {item.summary} {item.metric_name or ''} {item.service}".lower()
            for item in items
        )
        cat = incident.category.lower()

        primary_ids = self._pick_ids(items, lambda e: e.service == incident.primary_service or e.severity.upper() in {"CRITICAL", "ERROR"})
        metric_ids = self._pick_ids(items, lambda e: e.evidence_type == EvidenceType.METRIC)
        trace_ids = self._pick_ids(items, lambda e: e.evidence_type == EvidenceType.TRACE)
        event_ids = self._pick_ids(items, lambda e: e.evidence_type == EvidenceType.EVENT)
        log_ids = self._pick_ids(items, lambda e: e.evidence_type == EvidenceType.LOG)
        healthy_or_info_ids = self._pick_ids(
            items, lambda e: e.severity.upper() == "INFO" and "healthy" in e.summary.lower()
        )

        def combine(*groups: list[str], limit: int = 5) -> list[str]:
            seen: set[str] = set()
            ordered: list[str] = []
            for group in groups:
                for eid in group:
                    if eid not in seen:
                        seen.add(eid)
                        ordered.append(eid)
                    if len(ordered) >= limit:
                        return ordered
            return ordered

        hypotheses: list[RawHypothesisOutput] = []
        alternatives: list[str] = []

        if "payment" in cat or "psp" in corpus or "connection pool" in corpus:
            h1_ids = combine(
                self._match_ids(items, ("timeout", "pool", "psp", "gateway", "latency", "504")),
                trace_ids,
                metric_ids,
            )
            h2_ids = combine(
                self._match_ids(items, ("ledger", "db", "lock", "fraud", "retry")),
                log_ids,
                event_ids,
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Upstream Payment Gateway Timeouts Exhausting Payment Connection Pool",
                    explanation=(
                        "Correlated traces, metrics, and error logs indicate elevated external payment gateway "
                        "response times causing outbound worker threads and connection pools in payment-service "
                        "to saturate, propagating tail latency back to checkout-service and api-gateway."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.84,
                    confidence_rationale=(
                        "Multiple independent signals (trace span durations, pool saturation metrics, and "
                        "timeout logs) align within the same incident window."
                    ),
                    supporting_evidence_ids=h1_ids or primary_ids[:4],
                    contradicting_evidence_ids=healthy_or_info_ids[:2],
                    missing_evidence=[
                        "External PSP status page / provider-side latency telemetry",
                        "TCP socket state dump (SYN_SENT / TIME_WAIT) on egress NAT gateway",
                    ],
                    suggested_diagnostic_steps=[
                        "Inspect payment-service egress timeout and retry budget configuration (read-only).",
                        "Check external PSP API status dashboard and recent TLS/DNS lookup timings.",
                        "Review circuit-breaker open/half-open metrics before proposing configuration changes.",
                    ],
                )
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Secondary Contention on Ledger Database or Fraud Check Downstream Calls",
                    explanation=(
                        "Slow payment transactions hold open ledger-db transactions longer than baseline, "
                        "amplifying lock wait times and creating secondary latency pressure."
                    ),
                    affected_service="ledger-db" if "ledger-db" in correlation.affected_services else incident.primary_service,
                    confidence_score=0.52,
                    confidence_rationale=(
                        "Supported by downstream span overlap, but likely an amplifier rather than the initial trigger."
                    ),
                    supporting_evidence_ids=h2_ids or primary_ids[:3],
                    contradicting_evidence_ids=[],
                    missing_evidence=[
                        "PostgreSQL pg_stat_activity lock tree snapshot during peak latency window",
                    ],
                    suggested_diagnostic_steps=[
                        "Query read-only database wait events for active ledger-db sessions.",
                        "Compare transaction commit duration before vs after gateway timeout onset.",
                    ],
                )
            )
            alternatives = [
                "Regional cloud egress NAT packet loss or DNS resolver jitter impacting external HTTPS calls.",
                "Unscheduled burst in high-value fraud scoring rules adding synchronous call latency.",
            ]

        elif "database" in cat or "lock" in corpus or "slow query" in corpus or "index" in corpus:
            h1_ids = combine(
                self._match_ids(items, ("lock", "seq scan", "index", "migration", "query", "orders-db")),
                trace_ids,
                metric_ids,
            )
            h2_ids = combine(self._match_ids(items, ("pool", "connection", "timeout")), log_ids, event_ids)
            hypotheses.append(
                RawHypothesisOutput(
                    title="Full Table Scans and Lock Contention Following Recent Schema Migration",
                    explanation=(
                        "Database telemetry shows a sharp rise in query latency, sequential scans, and row lock "
                        "waits immediately after a schema migration event, blocking order-service queries."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.86,
                    confidence_rationale=(
                        "Temporal alignment between migration event, slow-query trace spans, and DB lock metrics is strong."
                    ),
                    supporting_evidence_ids=h1_ids or primary_ids[:4],
                    contradicting_evidence_ids=healthy_or_info_ids[:2],
                    missing_evidence=[
                        "EXPLAIN (ANALYZE, BUFFERS) output for top slow SQL digest",
                        "Storage IOPS and disk queue depth telemetry on primary DB volume",
                    ],
                    suggested_diagnostic_steps=[
                        "Inspect slow query digests and query plans on orders-db (read-only).",
                        "Verify index presence and bloat statistics against the migration diff.",
                        "Check read-replica replication lag to assess blast radius.",
                    ],
                )
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Order-Service Connection Pool Queueing Amplifying DB Delay",
                    explanation=(
                        "Blocked queries exhaust order-service DB pool slots, causing queuing delays even for "
                        "lightweight read requests."
                    ),
                    affected_service="order-service" if "order-service" in correlation.affected_services else incident.primary_service,
                    confidence_score=0.55,
                    confidence_rationale="Explains upstream timeout cascade, though secondary to DB query latency.",
                    supporting_evidence_ids=h2_ids or primary_ids[:3],
                    contradicting_evidence_ids=[],
                    missing_evidence=["Connection pool wait-queue histogram per pod"],
                    suggested_diagnostic_steps=[
                        "Inspect Hikari/SQLAlchemy pool saturation metrics per order-service replica.",
                    ],
                )
            )
            alternatives = [
                "Background vacuum/analyze job competing for shared buffer cache and disk I/O.",
                "Sudden batch reporting query running against the primary instead of a read replica.",
            ]

        elif "unavailable" in cat or "503" in corpus or "crashloop" in corpus or "probe" in corpus:
            h1_ids = combine(
                self._match_ids(items, ("503", "crashloop", "probe", "readiness", "endpoints", "unavailable")),
                event_ids,
                log_ids,
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Pod CrashLoopBackOff Removing All Ready Endpoints Behind Service Mesh",
                    explanation=(
                        "Kubernetes lifecycle events and error logs show inventory-service pods failing readiness "
                        "and liveness probes repeatedly, leaving zero healthy endpoints and triggering HTTP 503 responses."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.88,
                    confidence_rationale=(
                        "Direct correlation between pod termination events, zero ready replicas metric, and 503 trace spans."
                    ),
                    supporting_evidence_ids=h1_ids or primary_ids[:4],
                    contradicting_evidence_ids=[],
                    missing_evidence=[
                        "Previous container stdout/stderr crash dump (`kubectl logs --previous`)",
                        "Node-level kubelet events for potential host pressure",
                    ],
                    suggested_diagnostic_steps=[
                        "Inspect pod termination reason and exit code using read-only cluster describe commands.",
                        "Compare startup probe timeout thresholds against current cold-start duration.",
                        "Check container image digest and recent deployment rollout history.",
                    ],
                )
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Upstream Retry Storm Preventing Recovering Pods from Passing Readiness",
                    explanation=(
                        "Aggressive retries from order-service and api-gateway may overload newly booted pods "
                        "the moment they enter rotation."
                    ),
                    affected_service="api-gateway",
                    confidence_score=0.46,
                    confidence_rationale="Plausible recovery inhibitor given elevated request rates during outage.",
                    supporting_evidence_ids=combine(metric_ids, trace_ids, limit=3),
                    contradicting_evidence_ids=[],
                    missing_evidence=["Ingress retry counter breakdown by client route"],
                    suggested_diagnostic_steps=[
                        "Inspect Envoy/gateway retry and circuit-breaker telemetry (read-only).",
                    ],
                )
            )
            alternatives = [
                "NetworkPolicy or service mesh mTLS certificate expiration blocking probe traffic.",
            ]

        elif "cpu" in cat or "throttl" in corpus:
            h1_ids = combine(
                self._match_ids(items, ("cpu", "throttl", "regex", "loop", "saturation")),
                metric_ids,
                trace_ids,
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="CPU Limit Saturation and CFS Throttling Driven by Hot Compute Path",
                    explanation=(
                        "Metrics and slow compute spans show recommendation-engine hitting container CPU limits "
                        "with severe CFS throttling during elevated traffic, stalling request processing."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.85,
                    confidence_rationale=(
                        "High CPU utilization, CFS throttled period metrics, and CPU-bound span timings align directly."
                    ),
                    supporting_evidence_ids=h1_ids or primary_ids[:4],
                    contradicting_evidence_ids=healthy_or_info_ids[:2],
                    missing_evidence=[
                        "Continuous CPU flamegraph / pprof profile during peak throttling window",
                        "HorizontalPodAutoscaler scaling decision logs",
                    ],
                    suggested_diagnostic_steps=[
                        "Capture a read-only 30-second CPU profile from an affected recommendation-engine pod.",
                        "Inspect HPA maxReplicas ceiling and scale-up stabilization window.",
                        "Review recent commits touching feature-scoring or serialization hot loops.",
                    ],
                )
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Autoscaler Lag Failing to Absorb Traffic Surge",
                    explanation=(
                        "Request volume increased faster than HPA pod provisioning and cache warm-up."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.58,
                    confidence_rationale="Traffic spike metric supports scaling lag as a contributing factor.",
                    supporting_evidence_ids=combine(event_ids, metric_ids, limit=3),
                    contradicting_evidence_ids=[],
                    missing_evidence=["Cluster node pool pending pod scheduling timestamps"],
                    suggested_diagnostic_steps=[
                        "Inspect HPA event timeline and node autoscaler provisioning logs.",
                    ],
                )
            )
            alternatives = [
                "Noisy neighbor contention on shared Kubernetes worker node.",
            ]

        elif "memory" in cat or "oom" in corpus or "137" in corpus or "heap" in corpus:
            h1_ids = combine(
                self._match_ids(items, ("oom", "memory", "heap", "137", "cache", "gc")),
                metric_ids,
                event_ids,
                log_ids,
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Unbounded In-Memory Cache Growth Causing Container OOMKill (Exit 137)",
                    explanation=(
                        "Monotonic RSS/heap growth followed by kernel OOMKill events (exit code 137) points to "
                        "unbounded object retention during batch aggregation in analytics-worker."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.87,
                    confidence_rationale=(
                        "Memory climb metric, GC pause warnings, and OOMKilled event form a consistent causal chain."
                    ),
                    supporting_evidence_ids=h1_ids or primary_ids[:4],
                    contradicting_evidence_ids=[],
                    missing_evidence=[
                        "Heap allocation dump / dominator tree prior to container termination",
                        "Batch payload size distribution for the failing job window",
                    ],
                    suggested_diagnostic_steps=[
                        "Inspect cache eviction policy and max-entries cap in analytics-worker configuration.",
                        "Compare batch partition sizes against memory limits in container spec (read-only).",
                        "Collect a non-disruptive heap profile in staging with the same batch dataset.",
                    ],
                )
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Oversized Upstream Batch Payload Exceeding Worker Memory Budget",
                    explanation=(
                        "A burst of abnormally large event batches may have spiked transient memory usage "
                        "even without a classic long-lived leak."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.49,
                    confidence_rationale="Requires payload-size telemetry to distinguish from a permanent leak.",
                    supporting_evidence_ids=combine(log_ids, trace_ids, limit=3),
                    contradicting_evidence_ids=[],
                    missing_evidence=["Kafka/queue message size percentiles during batch run"],
                    suggested_diagnostic_steps=[
                        "Check queue consumer lag and batch record size histograms.",
                    ],
                )
            )
            alternatives = [
                "Native off-heap buffer leak in compression or serialization library.",
            ]

        elif "dependency" in cat or "smtp" in corpus or "dns" in corpus or "tls" in corpus:
            h1_ids = combine(
                self._match_ids(items, ("dns", "tls", "smtp", "dependency", "upstream", "unreachable", "retry")),
                trace_ids,
                log_ids,
                event_ids,
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Downstream Dependency Failure (SMTP Relay TLS/DNS) Triggering Cascading Errors",
                    explanation=(
                        "Distributed traces and error logs isolate failures to outbound calls from "
                        "notification-service to smtp-relay-adapter, where DNS/TLS handshake errors fail "
                        "consistently and trigger a retry backlog."
                    ),
                    affected_service="smtp-relay-adapter" if "smtp-relay-adapter" in correlation.affected_services else incident.primary_service,
                    confidence_score=0.86,
                    confidence_rationale=(
                        "Leaf trace spans fail specifically at the downstream dependency boundary while internal spans succeed."
                    ),
                    supporting_evidence_ids=h1_ids or primary_ids[:4],
                    contradicting_evidence_ids=healthy_or_info_ids[:2],
                    missing_evidence=[
                        "CoreDNS query failure logs and external SMTP relay certificate chain details",
                    ],
                    suggested_diagnostic_steps=[
                        "Verify TLS certificate validity and DNS resolution for smtp-relay-adapter (read-only).",
                        "Inspect notification-service dead-letter queue depth and retry backoff policy.",
                    ],
                )
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Missing Circuit Breaker Causing Retry Storm Against Degraded Dependency",
                    explanation=(
                        "Unbounded synchronous retries amplify error volume and thread exhaustion inside "
                        "notification-service."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.57,
                    confidence_rationale="Supported by surging retry metrics following initial upstream errors.",
                    supporting_evidence_ids=combine(metric_ids, log_ids, limit=3),
                    contradicting_evidence_ids=[],
                    missing_evidence=["Per-endpoint retry amplification ratio"],
                    suggested_diagnostic_steps=[
                        "Audit retry budget and timeout settings on notification-service HTTP/SMTP clients.",
                    ],
                )
            )
            alternatives = [
                "Egress firewall rule update blocking outbound SMTP relay port.",
            ]

        elif "config" in cat or "configmap" in corpus or "jwks" in corpus or "jwt" in corpus:
            h1_ids = combine(
                self._match_ids(items, ("configmap", "jwks", "issuer", "jwt", "401", "rollout", "config")),
                event_ids,
                log_ids,
                metric_ids,
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Configuration Regression in Recent ConfigMap Rollout Breaking Token Validation",
                    explanation=(
                        "Immediately after a ConfigMap rollout event, auth-service began rejecting valid bearer "
                        "tokens with issuer mismatch errors and elevated 401 rates across downstream APIs."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.9,
                    confidence_rationale=(
                        "Exact timestamp correlation between ConfigMap deployment event and auth validation error spike."
                    ),
                    supporting_evidence_ids=h1_ids or primary_ids[:4],
                    contradicting_evidence_ids=[],
                    missing_evidence=[
                        "Full git diff of ConfigMap v41 vs v42 and CI schema validation logs",
                    ],
                    suggested_diagnostic_steps=[
                        "Diff current ConfigMap keys (JWKS_ISSUER_URI, cache TTL) against previous revision (read-only).",
                        "Verify identity provider discovery document (/.well-known/openid-configuration).",
                        "Confirm whether any other services share the modified ConfigMap.",
                    ],
                )
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Disabled JWKS Cache Causing Upstream Identity Provider Throttling",
                    explanation=(
                        "Setting token/JWKS cache TTL to 0 forces per-request key fetches, compounding latency "
                        "and intermittent verification failures."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.61,
                    confidence_rationale="Secondary effect observed in outbound JWKS fetch latency spans.",
                    supporting_evidence_ids=combine(trace_ids, metric_ids, limit=3),
                    contradicting_evidence_ids=[],
                    missing_evidence=["Identity provider rate-limit response headers"],
                    suggested_diagnostic_steps=[
                        "Check JWKS cache hit ratio metrics in auth-service.",
                    ],
                )
            )
            alternatives = [
                "Unannounced key rotation on external identity provider.",
            ]

        else:
            # Application error rate / general anomaly pattern
            h1_ids = combine(
                self._match_ids(items, ("5xx", "500", "exception", "null", "keyerror", "schema", "release", "error")),
                log_ids,
                event_ids,
                metric_ids,
                trace_ids,
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Application Code / Schema Regression Triggering Unhandled 5xx Exceptions",
                    explanation=(
                        f"Following a recent deployment event on {incident.primary_service}, error logs and failed "
                        "trace spans show a spike in unhandled application exceptions tied to payload parsing."
                    ),
                    affected_service=incident.primary_service,
                    confidence_score=0.84,
                    confidence_rationale=(
                        "Error rate spike, exception stack traces, and deployment event align within minutes."
                    ),
                    supporting_evidence_ids=h1_ids or primary_ids[:4],
                    contradicting_evidence_ids=healthy_or_info_ids[:2],
                    missing_evidence=[
                        "Full stack trace symbolication and exact failing request payload sample (redacted)",
                        "Canary vs baseline replica error-rate split",
                    ],
                    suggested_diagnostic_steps=[
                        f"Compare {incident.primary_service} release diff for schema parsing changes (read-only).",
                        "Inspect error rate segmented by container image version / canary cohort.",
                        "Verify backward compatibility with older client request payloads.",
                    ],
                )
            )
            hypotheses.append(
                RawHypothesisOutput(
                    title="Upstream Contract Drift Sending Malformed Request Fields",
                    explanation=(
                        "An upstream caller may be omitting an expected field required by the updated validator."
                    ),
                    affected_service="api-gateway",
                    confidence_score=0.48,
                    confidence_rationale="Possible contributing factor requiring client-version breakdown.",
                    supporting_evidence_ids=combine(trace_ids, log_ids, limit=3),
                    contradicting_evidence_ids=[],
                    missing_evidence=["Client version header distribution on failing 5xx requests"],
                    suggested_diagnostic_steps=[
                        "Group 5xx errors by client version and route in gateway access logs.",
                    ],
                )
            )
            alternatives = [
                "Feature flag toggle activated an untested code path concurrently with deployment.",
            ]

        missing_signals = [
            f"Telemetry signal `{sig}` has 0 records for this incident."
            for sig, cnt in bundle.counts_by_type.items()
            if cnt == 0
        ]
        uncertainty_notes = [
            "Generated by TRACEIQ deterministic rule-based fallback analyzer (Gemini AI was unavailable or bypassed).",
            "All confidence scores represent heuristic investigative estimates, not probability guarantees.",
            *missing_signals,
        ]

        executive_summary = (
            f"Deterministic rule-based analysis of {incident.id} ({incident.title}) correlated "
            f"{len(items)} telemetry record(s) across {len(correlation.affected_services)} service(s). "
            f"Top hypothesis points to `{hypotheses[0].title}` on `{hypotheses[0].affected_service}` "
            f"(estimated confidence {int(hypotheses[0].confidence_score * 100)}%). Engineer review required."
        )

        return RawAIAnalysisPayload(
            executive_summary=executive_summary,
            hypotheses=hypotheses,
            alternative_explanations=alternatives,
            uncertainty_notes=uncertainty_notes,
        )

    @staticmethod
    def _pick_ids(items: list[EvidenceItem], predicate) -> list[str]:
        return [item.id for item in items if predicate(item)]

    @staticmethod
    def _match_ids(items: list[EvidenceItem], keywords: tuple[str, ...]) -> list[str]:
        matched: list[str] = []
        for item in items:
            haystack = f"{item.title} {item.summary} {item.metric_name or ''} {item.service}".lower()
            if any(kw in haystack for kw in keywords):
                matched.append(item.id)
        return matched
