"""Reproducible, realistic simulated OpenTelemetry demo dataset for TRACEIQ.

Covers all 8 required cloud-native incident scenarios with consistent timestamps,
service names, distributed trace IDs, metrics, logs, and Kubernetes/system events,
plus a pre-completed payment-service investigation so investigation history and
average investigation duration are immediately verifiable from stored data.
"""

from __future__ import annotations

from backend.models.schemas import (
    AnalysisMode,
    CorrelationSummary,
    EngineerReview,
    EvidenceItem,
    EvidenceType,
    Hypothesis,
    IncidentDetail,
    IncidentStatus,
    InvestigationRecord,
    InvestigationStep,
    ReviewStatus,
    ServiceEdge,
    ServiceHealthStatus,
    ServiceNode,
    Severity,
    TimelineEntry,
)
from backend.storage.base import StorageRepository


def build_demo_topology() -> tuple[list[ServiceNode], list[ServiceEdge]]:
    services = [
        ServiceNode(
            name="api-gateway",
            tier="edge",
            team="platform-edge",
            runtime="Envoy / Go 1.23",
            health=ServiceHealthStatus.DEGRADED,
            active_incident_ids=["INC-2026-001", "INC-2026-003", "INC-2026-007", "INC-2026-008"],
            latency_p99_ms=1420.0,
            error_rate_pct=4.8,
            cpu_pct=54.2,
            memory_pct=61.0,
            is_simulated=True,
        ),
        ServiceNode(
            name="auth-service",
            tier="core",
            team="identity-security",
            runtime="Go 1.23",
            health=ServiceHealthStatus.CRITICAL,
            active_incident_ids=["INC-2026-007"],
            latency_p99_ms=310.0,
            error_rate_pct=27.4,
            cpu_pct=38.0,
            memory_pct=49.5,
            is_simulated=True,
        ),
        ServiceNode(
            name="checkout-service",
            tier="core",
            team="commerce-core",
            runtime="Python 3.12 / FastAPI",
            health=ServiceHealthStatus.CRITICAL,
            active_incident_ids=["INC-2026-001", "INC-2026-008"],
            latency_p99_ms=2640.0,
            error_rate_pct=18.6,
            cpu_pct=62.5,
            memory_pct=67.8,
            is_simulated=True,
        ),
        ServiceNode(
            name="payment-service",
            tier="core",
            team="payments-sre",
            runtime="Java 21 / Spring Boot",
            health=ServiceHealthStatus.CRITICAL,
            active_incident_ids=["INC-2026-001"],
            latency_p99_ms=4820.0,
            error_rate_pct=9.4,
            cpu_pct=71.2,
            memory_pct=74.0,
            is_simulated=True,
        ),
        ServiceNode(
            name="fraud-check-service",
            tier="domain",
            team="risk-ml",
            runtime="Python 3.12",
            health=ServiceHealthStatus.HEALTHY,
            active_incident_ids=[],
            latency_p99_ms=92.0,
            error_rate_pct=0.2,
            cpu_pct=34.0,
            memory_pct=52.0,
            is_simulated=True,
        ),
        ServiceNode(
            name="ledger-db",
            tier="data",
            team="payments-sre",
            runtime="PostgreSQL 16",
            health=ServiceHealthStatus.DEGRADED,
            active_incident_ids=["INC-2026-001"],
            latency_p99_ms=415.0,
            error_rate_pct=0.6,
            cpu_pct=68.5,
            memory_pct=79.0,
            is_simulated=True,
        ),
        ServiceNode(
            name="order-service",
            tier="core",
            team="fulfillment",
            runtime="Go 1.23",
            health=ServiceHealthStatus.DEGRADED,
            active_incident_ids=["INC-2026-002", "INC-2026-003"],
            latency_p99_ms=3180.0,
            error_rate_pct=6.1,
            cpu_pct=47.0,
            memory_pct=58.2,
            is_simulated=True,
        ),
        ServiceNode(
            name="orders-db",
            tier="data",
            team="data-platform",
            runtime="PostgreSQL 16",
            health=ServiceHealthStatus.CRITICAL,
            active_incident_ids=["INC-2026-002"],
            latency_p99_ms=2890.0,
            error_rate_pct=2.9,
            cpu_pct=88.4,
            memory_pct=82.1,
            is_simulated=True,
        ),
        ServiceNode(
            name="inventory-service",
            tier="domain",
            team="fulfillment",
            runtime="Node.js 22",
            health=ServiceHealthStatus.CRITICAL,
            active_incident_ids=["INC-2026-003"],
            latency_p99_ms=5000.0,
            error_rate_pct=100.0,
            cpu_pct=12.0,
            memory_pct=41.0,
            is_simulated=True,
        ),
        ServiceNode(
            name="recommendation-engine",
            tier="domain",
            team="personalization",
            runtime="Python 3.12 / FastAPI",
            health=ServiceHealthStatus.CRITICAL,
            active_incident_ids=["INC-2026-004"],
            latency_p99_ms=2240.0,
            error_rate_pct=3.5,
            cpu_pct=99.4,
            memory_pct=64.0,
            is_simulated=True,
        ),
        ServiceNode(
            name="analytics-worker",
            tier="async",
            team="data-platform",
            runtime="Python 3.12 / Celery",
            health=ServiceHealthStatus.CRITICAL,
            active_incident_ids=["INC-2026-005"],
            latency_p99_ms=1120.0,
            error_rate_pct=14.2,
            cpu_pct=58.0,
            memory_pct=98.7,
            is_simulated=True,
        ),
        ServiceNode(
            name="notification-service",
            tier="async",
            team="messaging",
            runtime="Go 1.23",
            health=ServiceHealthStatus.DEGRADED,
            active_incident_ids=["INC-2026-006"],
            latency_p99_ms=1950.0,
            error_rate_pct=41.0,
            cpu_pct=44.5,
            memory_pct=55.0,
            is_simulated=True,
        ),
        ServiceNode(
            name="smtp-relay-adapter",
            tier="external-adapter",
            team="messaging",
            runtime="Go 1.23",
            health=ServiceHealthStatus.CRITICAL,
            active_incident_ids=["INC-2026-006"],
            latency_p99_ms=3400.0,
            error_rate_pct=87.5,
            cpu_pct=29.0,
            memory_pct=42.0,
            is_simulated=True,
        ),
        ServiceNode(
            name="event-bus",
            tier="infra",
            team="data-platform",
            runtime="Apache Kafka 3.8",
            health=ServiceHealthStatus.HEALTHY,
            active_incident_ids=[],
            latency_p99_ms=28.0,
            error_rate_pct=0.05,
            cpu_pct=41.0,
            memory_pct=66.0,
            is_simulated=True,
        ),
    ]

    edges = [
        ServiceEdge(source="api-gateway", target="auth-service", protocol="gRPC", criticality="tier-0", degraded=True),
        ServiceEdge(source="api-gateway", target="checkout-service", protocol="HTTP/2", criticality="tier-0", degraded=True),
        ServiceEdge(source="api-gateway", target="order-service", protocol="HTTP/2", criticality="tier-0", degraded=True),
        ServiceEdge(source="api-gateway", target="recommendation-engine", protocol="HTTP/2", criticality="tier-2", degraded=True),
        ServiceEdge(source="checkout-service", target="payment-service", protocol="gRPC", criticality="tier-0", degraded=True),
        ServiceEdge(source="checkout-service", target="inventory-service", protocol="gRPC", criticality="tier-1", degraded=True),
        ServiceEdge(source="payment-service", target="fraud-check-service", protocol="gRPC", criticality="tier-1", degraded=False),
        ServiceEdge(source="payment-service", target="ledger-db", protocol="PostgreSQL", criticality="tier-0", degraded=True),
        ServiceEdge(source="order-service", target="orders-db", protocol="PostgreSQL", criticality="tier-0", degraded=True),
        ServiceEdge(source="order-service", target="inventory-service", protocol="gRPC", criticality="tier-1", degraded=True),
        ServiceEdge(source="order-service", target="event-bus", protocol="Kafka", criticality="tier-1", degraded=False),
        ServiceEdge(source="event-bus", target="analytics-worker", protocol="Kafka", criticality="tier-2", degraded=True),
        ServiceEdge(source="event-bus", target="notification-service", protocol="Kafka", criticality="tier-2", degraded=True),
        ServiceEdge(source="notification-service", target="smtp-relay-adapter", protocol="HTTPS/TLS", criticality="tier-2", degraded=True),
    ]
    return services, edges


def build_demo_incidents_and_evidence() -> tuple[list[IncidentDetail], list[EvidenceItem]]:
    incidents: list[IncidentDetail] = []
    evidence: list[EvidenceItem] = []

    # =========================================================================
    # 1. PAYMENT SERVICE LATENCY (INC-2026-001)
    # =========================================================================
    inc1_ev = [
        EvidenceItem(
            id="EV-PAY-001",
            incident_id="INC-2026-001",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T11:02:00Z",
            service="payment-service",
            severity="CRITICAL",
            title="payment-service p99 HTTP latency surged to 4,820ms",
            summary="p99 request duration reached 4820ms compared to 210ms 7-day baseline (22.9x increase).",
            metric_name="http.server.request.duration.p99",
            metric_value=4820.0,
            metric_unit="ms",
            baseline_value=210.0,
            otel_resource={"service.name": "payment-service", "deployment.environment": "production-demo"},
            attributes={"route": "POST /v1/payments/authorize", "cluster": "us-east-prod-1"},
        ),
        EvidenceItem(
            id="EV-PAY-002",
            incident_id="INC-2026-001",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T11:02:30Z",
            service="payment-service",
            severity="CRITICAL",
            title="Outbound PSP HTTP connection pool saturation at 98.5%",
            summary="Active outbound PSP connections reached 197/200 with 64 threads blocked waiting for sockets.",
            metric_name="http.client.connection_pool.utilization",
            metric_value=98.5,
            metric_unit="%",
            baseline_value=32.0,
            otel_resource={"service.name": "payment-service"},
            attributes={"pool": "psp-egress-pool", "pending_threads": 64},
        ),
        EvidenceItem(
            id="EV-PAY-003",
            incident_id="INC-2026-001",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T11:03:12Z",
            service="payment-service",
            severity="ERROR",
            title="Span POST https://psp-gateway.example/v2/charge timed out at 4502ms",
            summary="Distributed trace shows 4502ms spent waiting on external PSP charge endpoint before read timeout.",
            trace_id="4bf92f3577b34da6a3ce929d0e0e4736",
            span_id="a2fb4a1d1a96d312",
            parent_span_id="00f067aa0ba902b7",
            duration_ms=4502.4,
            otel_resource={"service.name": "payment-service"},
            attributes={"http.status_code": 504, "peer.service": "external-psp-gateway", "retry.attempt": 2},
        ),
        EvidenceItem(
            id="EV-PAY-004",
            incident_id="INC-2026-001",
            evidence_type=EvidenceType.LOG,
            timestamp="2026-12-09T11:03:15Z",
            service="payment-service",
            severity="ERROR",
            title="SocketTimeoutException awaiting PSP authorization response",
            summary="PSP charge call failed after 4500ms timeout; connection pool exhausted. auth_header=Bearer sk_live_demo998877665544332211",
            trace_id="4bf92f3577b34da6a3ce929d0e0e4736",
            otel_resource={"service.name": "payment-service", "k8s.pod.name": "payment-service-7d9f8c-xk2p9"},
            attributes={
                "exception.type": "java.net.SocketTimeoutException",
                "authorization": "Bearer demo_secret_token_should_be_redacted",
                "retry_count": 2,
            },
        ),
        EvidenceItem(
            id="EV-PAY-005",
            incident_id="INC-2026-001",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T11:03:18Z",
            service="ledger-db",
            severity="WARN",
            title="Held ledger_entries row lock duration increased to 415ms",
            summary="Open payment transactions awaiting PSP callback held ledger row locks 4.6x longer than baseline.",
            trace_id="4bf92f3577b34da6a3ce929d0e0e4736",
            span_id="b91a2c3d4e5f6789",
            parent_span_id="00f067aa0ba902b7",
            duration_ms=415.0,
            otel_resource={"service.name": "ledger-db"},
            attributes={"db.system": "postgresql", "db.operation": "UPDATE ledger_entries"},
        ),
        EvidenceItem(
            id="EV-PAY-006",
            incident_id="INC-2026-001",
            evidence_type=EvidenceType.EVENT,
            timestamp="2026-12-09T11:04:00Z",
            service="checkout-service",
            severity="WARN",
            title="Circuit breaker entered HALF_OPEN on payment-service gRPC client",
            summary="Checkout gRPC client tripped slow-call-rate threshold (68% > 50% threshold over 60s).",
            otel_resource={"service.name": "checkout-service"},
            attributes={"event.domain": "resilience4j", "slow_call_rate_pct": 68.0},
        ),
        EvidenceItem(
            id="EV-PAY-007",
            incident_id="INC-2026-001",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T11:04:10Z",
            service="fraud-check-service",
            severity="INFO",
            title="fraud-check-service latency remained healthy at 92ms",
            summary="fraud-check-service p99 latency stayed within normal 80-110ms operating range throughout incident.",
            metric_name="rpc.server.duration.p99",
            metric_value=92.0,
            metric_unit="ms",
            baseline_value=88.0,
            otel_resource={"service.name": "fraud-check-service"},
            attributes={"status": "healthy"},
        ),
    ]
    incidents.append(
        IncidentDetail(
            id="INC-2026-001",
            title="Payment Service Tail Latency Spike (p99 > 4.8s)",
            category="Payment service latency",
            severity=Severity.CRITICAL,
            status=IncidentStatus.INVESTIGATING,
            primary_service="payment-service",
            affected_services=["payment-service", "checkout-service", "api-gateway", "ledger-db"],
            started_at="2026-12-09T11:01:30Z",
            detected_at="2026-12-09T11:02:05Z",
            summary="Checkout authorization requests experiencing severe p99 latency spikes and intermittent 504 timeouts.",
            impact_statement="Approximately 14% of live checkout payment authorizations exceeded the 3s SLO budget.",
            symptoms=[
                "payment-service p99 latency jumped from 210ms to 4,820ms",
                "Outbound PSP HTTP connection pool hit 98.5% utilization with 64 waiting threads",
                "checkout-service gRPC circuit breaker transitioned to HALF_OPEN",
            ],
            timeline=[
                TimelineEntry(timestamp="2026-12-09T11:02:00Z", service="payment-service", title="Latency SLO breached", description="p99 duration crossed 4.8s threshold", kind="metric", evidence_id="EV-PAY-001"),
                TimelineEntry(timestamp="2026-12-09T11:02:30Z", service="payment-service", title="Pool saturation alert", description="PSP egress pool utilization reached 98.5%", kind="metric", evidence_id="EV-PAY-002"),
                TimelineEntry(timestamp="2026-12-09T11:03:12Z", service="payment-service", title="External PSP timeout trace", description="Span timed out at 4502ms with HTTP 504", kind="trace", evidence_id="EV-PAY-003"),
                TimelineEntry(timestamp="2026-12-09T11:04:00Z", service="checkout-service", title="Circuit breaker tripped", description="Client slow-call threshold exceeded", kind="event", evidence_id="EV-PAY-006"),
            ],
            evidence_breakdown={"log": 1, "metric": 3, "trace": 2, "event": 1},
        )
    )
    evidence.extend(inc1_ev)

    # =========================================================================
    # 2. DATABASE RESPONSE DELAY (INC-2026-002)
    # =========================================================================
    inc2_ev = [
        EvidenceItem(
            id="EV-DB-001",
            incident_id="INC-2026-002",
            evidence_type=EvidenceType.EVENT,
            timestamp="2026-12-09T10:15:00Z",
            service="orders-db",
            severity="WARN",
            title="Schema migration v2026_12_09_drop_legacy_idx applied on orders-db",
            summary="Migration job dropped composite index idx_orders_customer_created without creating replacement concurrently.",
            otel_resource={"service.name": "orders-db"},
            attributes={"migration_id": "20261209_01", "actor": "ci-migration-runner"},
        ),
        EvidenceItem(
            id="EV-DB-002",
            incident_id="INC-2026-002",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T10:17:20Z",
            service="orders-db",
            severity="CRITICAL",
            title="orders-db p99 query latency rose to 2,890ms",
            summary="Primary PostgreSQL query execution p99 jumped from 35ms baseline to 2890ms (82.5x).",
            metric_name="db.client.operation.duration.p99",
            metric_value=2890.0,
            metric_unit="ms",
            baseline_value=35.0,
            otel_resource={"service.name": "orders-db"},
            attributes={"db.system": "postgresql", "table": "orders"},
        ),
        EvidenceItem(
            id="EV-DB-003",
            incident_id="INC-2026-002",
            evidence_type=EvidenceType.LOG,
            timestamp="2026-12-09T10:18:05Z",
            service="orders-db",
            severity="ERROR",
            title="Slow query sequential scan detected on table orders (4.2M rows)",
            summary="duration: 2841.3 ms execute: SELECT * FROM orders WHERE customer_id=$1 ORDER BY created_at DESC (Seq Scan; lock wait 910ms).",
            otel_resource={"service.name": "orders-db"},
            attributes={"rows_scanned": 4200000, "plan_node": "Seq Scan"},
        ),
        EvidenceItem(
            id="EV-DB-004",
            incident_id="INC-2026-002",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T10:18:40Z",
            service="order-service",
            severity="ERROR",
            title="Span SELECT orders by customer_id blocked for 3110ms",
            summary="order-service GET /v1/orders spent 2890ms in orders-db query plus 220ms waiting for DB pool slot.",
            trace_id="91c4e21a88b14e00b2a19d8f4a21c002",
            span_id="c102f8a712b34901",
            duration_ms=3110.0,
            otel_resource={"service.name": "order-service"},
            attributes={"db.pool.wait_ms": 220.0},
        ),
        EvidenceItem(
            id="EV-DB-005",
            incident_id="INC-2026-002",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T10:19:00Z",
            service="orders-db",
            severity="CRITICAL",
            title="PostgreSQL active waiting locks reached 47 sessions",
            summary="Active RowExclusive/AccessShare lock waiters spiked from baseline 1 to 47.",
            metric_name="postgresql.locks.waiting",
            metric_value=47.0,
            metric_unit="sessions",
            baseline_value=1.0,
            otel_resource={"service.name": "orders-db"},
        ),
    ]
    incidents.append(
        IncidentDetail(
            id="INC-2026-002",
            title="Orders Database Response Delay & Lock Contention",
            category="Database response delay",
            severity=Severity.HIGH,
            status=IncidentStatus.ACTIVE,
            primary_service="orders-db",
            affected_services=["orders-db", "order-service", "api-gateway"],
            started_at="2026-12-09T10:16:00Z",
            detected_at="2026-12-09T10:17:30Z",
            summary="Order history and status queries timing out due to severe PostgreSQL sequential scan delay.",
            impact_statement="Order lookup pages degraded globally with 6.1% timeout rate.",
            symptoms=[
                "orders-db p99 query duration increased from 35ms to 2,890ms",
                "47 active sessions blocked waiting on locks",
                "Sequential scans across 4.2M-row orders table",
            ],
            timeline=[
                TimelineEntry(timestamp="2026-12-09T10:15:00Z", service="orders-db", title="Schema migration executed", description="Dropped composite index idx_orders_customer_created", kind="event", evidence_id="EV-DB-001"),
                TimelineEntry(timestamp="2026-12-09T10:17:20Z", service="orders-db", title="DB p99 spike", description="Query latency climbed to 2,890ms", kind="metric", evidence_id="EV-DB-002"),
                TimelineEntry(timestamp="2026-12-09T10:18:05Z", service="orders-db", title="Seq Scan logged", description="Full table scan on 4.2M rows", kind="log", evidence_id="EV-DB-003"),
            ],
            evidence_breakdown={"log": 1, "metric": 2, "trace": 1, "event": 1},
        )
    )
    evidence.extend(inc2_ev)

    # =========================================================================
    # 3. SERVICE UNAVAILABLE (INC-2026-003)
    # =========================================================================
    inc3_ev = [
        EvidenceItem(
            id="EV-UNV-001",
            incident_id="INC-2026-003",
            evidence_type=EvidenceType.EVENT,
            timestamp="2026-12-09T09:40:10Z",
            service="inventory-service",
            severity="CRITICAL",
            title="Kubernetes pods entered CrashLoopBackOff (0/4 ready)",
            summary="All 4 inventory-service pods failed readiness & liveness HTTP probes on /healthz and were terminated.",
            otel_resource={"service.name": "inventory-service", "k8s.namespace.name": "commerce"},
            attributes={"ready_replicas": 0, "desired_replicas": 4, "reason": "CrashLoopBackOff"},
        ),
        EvidenceItem(
            id="EV-UNV-002",
            incident_id="INC-2026-003",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T09:40:45Z",
            service="inventory-service",
            severity="CRITICAL",
            title="inventory-service HTTP 503 rate hit 100%",
            summary="Envoy ingress reported zero healthy upstream endpoints for inventory-service cluster.",
            metric_name="http.server.error_503_ratio",
            metric_value=100.0,
            metric_unit="%",
            baseline_value=0.01,
            otel_resource={"service.name": "inventory-service"},
        ),
        EvidenceItem(
            id="EV-UNV-003",
            incident_id="INC-2026-003",
            evidence_type=EvidenceType.LOG,
            timestamp="2026-12-09T09:40:12Z",
            service="inventory-service",
            severity="ERROR",
            title="Startup fatal error: missing REDIS_CACHE_ADDR environment variable",
            summary="FatalError: Required env REDIS_CACHE_ADDR is undefined during boot; exiting with code 1.",
            otel_resource={"service.name": "inventory-service", "k8s.pod.name": "inventory-service-6b4f-m9x1q"},
            attributes={"exit_code": 1},
        ),
        EvidenceItem(
            id="EV-UNV-004",
            incident_id="INC-2026-003",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T09:41:02Z",
            service="order-service",
            severity="ERROR",
            title="gRPC ReserveInventory returned UNAVAILABLE (HTTP 503 no healthy upstream)",
            summary="order-service failed after 3 retries to inventory-service because service mesh had 0 endpoints.",
            trace_id="77d19f20c8a440019b12000000000003",
            span_id="d303e4f5a6b78901",
            duration_ms=145.2,
            otel_resource={"service.name": "order-service"},
            attributes={"rpc.grpc.status_code": 14, "retry_attempts": 3},
        ),
    ]
    incidents.append(
        IncidentDetail(
            id="INC-2026-003",
            title="Inventory Service Complete Outage (503 Service Unavailable)",
            category="Service unavailable",
            severity=Severity.CRITICAL,
            status=IncidentStatus.ACTIVE,
            primary_service="inventory-service",
            affected_services=["inventory-service", "order-service", "checkout-service", "api-gateway"],
            started_at="2026-12-09T09:40:00Z",
            detected_at="2026-12-09T09:40:20Z",
            summary="Inventory reservation API returning 100% HTTP 503 with zero ready Kubernetes endpoints.",
            impact_statement="New order stock reservations are blocked across web and mobile storefronts.",
            symptoms=[
                "0 of 4 Kubernetes replicas ready (CrashLoopBackOff)",
                "Envoy mesh returning 503 no healthy upstream",
                "Container boot logs report exit code 1",
            ],
            timeline=[
                TimelineEntry(timestamp="2026-12-09T09:40:10Z", service="inventory-service", title="CrashLoopBackOff event", description="All replicas failed readiness probe", kind="event", evidence_id="EV-UNV-001"),
                TimelineEntry(timestamp="2026-12-09T09:40:12Z", service="inventory-service", title="Fatal startup log", description="Container exited with code 1", kind="log", evidence_id="EV-UNV-003"),
                TimelineEntry(timestamp="2026-12-09T09:40:45Z", service="inventory-service", title="503 error rate 100%", description="Zero healthy upstream endpoints", kind="metric", evidence_id="EV-UNV-002"),
            ],
            evidence_breakdown={"log": 1, "metric": 1, "trace": 1, "event": 1},
        )
    )
    evidence.extend(inc3_ev)

    # =========================================================================
    # 4. CPU EXHAUSTION (INC-2026-004)
    # =========================================================================
    inc4_ev = [
        EvidenceItem(
            id="EV-CPU-001",
            incident_id="INC-2026-004",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T08:52:00Z",
            service="recommendation-engine",
            severity="CRITICAL",
            title="Container CPU utilization pinned at 99.4% with 82% CFS throttling",
            summary="All 6 recommendation-engine pods saturated their 2000m CPU limit with 82% throttled CFS periods.",
            metric_name="container.cpu.utilization",
            metric_value=99.4,
            metric_unit="%",
            baseline_value=36.0,
            otel_resource={"service.name": "recommendation-engine"},
            attributes={"cfs_throttled_periods_pct": 82.0, "cpu_limit_millicores": 2000},
        ),
        EvidenceItem(
            id="EV-CPU-002",
            incident_id="INC-2026-004",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T08:52:45Z",
            service="recommendation-engine",
            severity="WARN",
            title="Span rank_candidates_regex_filter consumed 1,980ms CPU time",
            summary="In-process feature filter span took 1980ms (baseline 42ms) with zero downstream I/O waits.",
            trace_id="66a19f20c8a440019b12000000000004",
            span_id="e404f5a6b7c89012",
            duration_ms=1980.0,
            otel_resource={"service.name": "recommendation-engine"},
            attributes={"code.function": "rank_candidates_regex_filter", "io_wait_ms": 0.4},
        ),
        EvidenceItem(
            id="EV-CPU-003",
            incident_id="INC-2026-004",
            evidence_type=EvidenceType.LOG,
            timestamp="2026-12-09T08:53:10Z",
            service="recommendation-engine",
            severity="WARN",
            title="Event loop lag exceeded 1,450ms; worker queue backlogged",
            summary="Uvicorn worker event loop blocked during synchronous regex scoring across 4,500 catalog items.",
            otel_resource={"service.name": "recommendation-engine"},
            attributes={"event_loop_lag_ms": 1450, "catalog_batch_size": 4500},
        ),
        EvidenceItem(
            id="EV-CPU-004",
            incident_id="INC-2026-004",
            evidence_type=EvidenceType.EVENT,
            timestamp="2026-12-09T08:53:30Z",
            service="recommendation-engine",
            severity="WARN",
            title="HPA reached maxReplicas ceiling (6/6) during flash sale surge",
            summary="HorizontalPodAutoscaler could not scale beyond maxReplicas=6 while RPS increased 3.4x.",
            otel_resource={"service.name": "recommendation-engine"},
            attributes={"hpa_current": 6, "hpa_max": 6, "rps_multiplier": 3.4},
        ),
    ]
    incidents.append(
        IncidentDetail(
            id="INC-2026-004",
            title="Recommendation Engine CPU Exhaustion & CFS Throttling",
            category="CPU exhaustion",
            severity=Severity.HIGH,
            status=IncidentStatus.ACTIVE,
            primary_service="recommendation-engine",
            affected_services=["recommendation-engine", "api-gateway"],
            started_at="2026-12-09T08:51:00Z",
            detected_at="2026-12-09T08:52:05Z",
            summary="Recommendation API experiencing 99.4% CPU saturation and 2.2s p99 latency during flash sale traffic.",
            impact_statement="Homepage personalized carousels falling back to static defaults on 3.5% of requests.",
            symptoms=[
                "CPU utilization saturated at 99.4% with 82% CFS throttling",
                "Compute span rank_candidates_regex_filter taking 1,980ms",
                "HPA capped at maxReplicas=6",
            ],
            timeline=[
                TimelineEntry(timestamp="2026-12-09T08:52:00Z", service="recommendation-engine", title="CPU limit saturated", description="99.4% utilization and 82% CFS throttling", kind="metric", evidence_id="EV-CPU-001"),
                TimelineEntry(timestamp="2026-12-09T08:52:45Z", service="recommendation-engine", title="CPU-bound span traced", description="rank_candidates_regex_filter took 1980ms", kind="trace", evidence_id="EV-CPU-002"),
                TimelineEntry(timestamp="2026-12-09T08:53:30Z", service="recommendation-engine", title="HPA ceiling reached", description="Autoscaler capped at 6/6 replicas", kind="event", evidence_id="EV-CPU-004"),
            ],
            evidence_breakdown={"log": 1, "metric": 1, "trace": 1, "event": 1},
        )
    )
    evidence.extend(inc4_ev)

    # =========================================================================
    # 5. MEMORY EXHAUSTION (INC-2026-005)
    # =========================================================================
    inc5_ev = [
        EvidenceItem(
            id="EV-MEM-001",
            incident_id="INC-2026-005",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T07:30:00Z",
            service="analytics-worker",
            severity="CRITICAL",
            title="Container RSS memory climbed monotonically to 98.7% (3.95 GiB / 4 GiB)",
            summary="Worker memory climbed steadily from 1.2 GiB to 3.95 GiB over 45 minutes without post-batch release.",
            metric_name="container.memory.utilization",
            metric_value=98.7,
            metric_unit="%",
            baseline_value=42.0,
            otel_resource={"service.name": "analytics-worker"},
            attributes={"rss_mib": 4042, "limit_mib": 4096},
        ),
        EvidenceItem(
            id="EV-MEM-002",
            incident_id="INC-2026-005",
            evidence_type=EvidenceType.LOG,
            timestamp="2026-12-09T07:31:15Z",
            service="analytics-worker",
            severity="WARN",
            title="In-memory session_agg_cache grew to 1,420,000 entries (no TTL/max-size)",
            summary="GC pause lasted 1,640ms reclaiming only 2% heap; dictionary session_agg_cache retains every processed partition key.",
            otel_resource={"service.name": "analytics-worker"},
            attributes={"cache_entries": 1420000, "gc_pause_ms": 1640},
        ),
        EvidenceItem(
            id="EV-MEM-003",
            incident_id="INC-2026-005",
            evidence_type=EvidenceType.EVENT,
            timestamp="2026-12-09T07:32:04Z",
            service="analytics-worker",
            severity="CRITICAL",
            title="Kernel OOMKilled analytics-worker-5f9d-q1w2e (exit code 137)",
            summary="Linux OOM killer terminated container after exceeding cgroup memory limit of 4096 MiB.",
            otel_resource={"service.name": "analytics-worker"},
            attributes={"exit_code": 137, "reason": "OOMKilled"},
        ),
        EvidenceItem(
            id="EV-MEM-004",
            incident_id="INC-2026-005",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T07:31:50Z",
            service="analytics-worker",
            severity="ERROR",
            title="Span aggregate_hourly_clickstream aborted mid-batch after 1120ms",
            summary="Kafka batch consumer span terminated before offset commit during OOM restart.",
            trace_id="55a19f20c8a440019b12000000000005",
            span_id="f505a6b7c8d90123",
            duration_ms=1120.0,
            otel_resource={"service.name": "analytics-worker"},
            attributes={"messaging.system": "kafka", "batch_records": 50000},
        ),
    ]
    incidents.append(
        IncidentDetail(
            id="INC-2026-005",
            title="Analytics Worker Memory Exhaustion & Repeated OOMKills (Exit 137)",
            category="Memory exhaustion",
            severity=Severity.HIGH,
            status=IncidentStatus.ACTIVE,
            primary_service="analytics-worker",
            affected_services=["analytics-worker", "event-bus"],
            started_at="2026-12-09T07:28:00Z",
            detected_at="2026-12-09T07:30:10Z",
            summary="Batch analytics workers repeatedly OOMKilled while consuming clickstream partitions from Kafka.",
            impact_statement="Real-time business metrics dashboards lagging 35 minutes behind live traffic.",
            symptoms=[
                "Memory usage rose monotonically to 98.7% (4042/4096 MiB)",
                "Unbounded session_agg_cache reached 1.42M entries",
                "Pods terminated with exit code 137 (OOMKilled)",
            ],
            timeline=[
                TimelineEntry(timestamp="2026-12-09T07:30:00Z", service="analytics-worker", title="Memory crossed 98%", description="RSS reached 3.95 GiB without GC relief", kind="metric", evidence_id="EV-MEM-001"),
                TimelineEntry(timestamp="2026-12-09T07:31:15Z", service="analytics-worker", title="Cache bloat warning", description="session_agg_cache held 1.42M entries", kind="log", evidence_id="EV-MEM-002"),
                TimelineEntry(timestamp="2026-12-09T07:32:04Z", service="analytics-worker", title="OOMKilled (exit 137)", description="Container terminated by kernel OOM killer", kind="event", evidence_id="EV-MEM-003"),
            ],
            evidence_breakdown={"log": 1, "metric": 1, "trace": 1, "event": 1},
        )
    )
    evidence.extend(inc5_ev)

    # =========================================================================
    # 6. FAILED SERVICE DEPENDENCY (INC-2026-006)
    # =========================================================================
    inc6_ev = [
        EvidenceItem(
            id="EV-DEP-001",
            incident_id="INC-2026-006",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T06:45:10Z",
            service="smtp-relay-adapter",
            severity="ERROR",
            title="TLS handshake failed to upstream relay.mail-provider.example:587",
            summary="Leaf span failed with x509 certificate expired error after 3,390ms handshake attempts.",
            trace_id="44a19f20c8a440019b12000000000006",
            span_id="a606b7c8d9e01234",
            duration_ms=3390.0,
            otel_resource={"service.name": "smtp-relay-adapter"},
            attributes={"tls.error": "x509: certificate has expired", "upstream_host": "relay.mail-provider.example"},
        ),
        EvidenceItem(
            id="EV-DEP-002",
            incident_id="INC-2026-006",
            evidence_type=EvidenceType.LOG,
            timestamp="2026-12-09T06:45:14Z",
            service="notification-service",
            severity="ERROR",
            title="Failed to deliver order confirmation email via smtp-relay-adapter",
            summary="Downstream dependency smtp-relay-adapter returned 502 Bad Gateway; queueing immediate retry #4.",
            trace_id="44a19f20c8a440019b12000000000006",
            otel_resource={"service.name": "notification-service"},
            attributes={"recipient": "customer@example.com", "retry_attempt": 4},
        ),
        EvidenceItem(
            id="EV-DEP-003",
            incident_id="INC-2026-006",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T06:46:00Z",
            service="smtp-relay-adapter",
            severity="CRITICAL",
            title="smtp-relay-adapter error rate surged to 87.5%",
            summary="Outbound delivery failures climbed from 0.1% baseline to 87.5%, with retry queue depth at 18,400.",
            metric_name="rpc.client.error_rate",
            metric_value=87.5,
            metric_unit="%",
            baseline_value=0.1,
            otel_resource={"service.name": "smtp-relay-adapter"},
            attributes={"retry_queue_depth": 18400},
        ),
        EvidenceItem(
            id="EV-DEP-004",
            incident_id="INC-2026-006",
            evidence_type=EvidenceType.EVENT,
            timestamp="2026-12-09T06:44:00Z",
            service="smtp-relay-adapter",
            severity="WARN",
            title="Upstream relay intermediate CA certificate expired at 06:44:00Z",
            summary="TLS monitor recorded expired certificate chain on external SMTP relay endpoint.",
            otel_resource={"service.name": "smtp-relay-adapter"},
            attributes={"cert_expiry": "2026-12-09T06:44:00Z"},
        ),
    ]
    incidents.append(
        IncidentDetail(
            id="INC-2026-006",
            title="Notification Delivery Failure Due to Downstream SMTP Relay TLS Error",
            category="Failed service dependency",
            severity=Severity.MEDIUM,
            status=IncidentStatus.ACTIVE,
            primary_service="notification-service",
            affected_services=["notification-service", "smtp-relay-adapter"],
            started_at="2026-12-09T06:44:00Z",
            detected_at="2026-12-09T06:45:30Z",
            summary="Transactional email notifications failing at 41% due to downstream smtp-relay-adapter TLS errors.",
            impact_statement="Order confirmation and password reset emails delayed in retry queue.",
            symptoms=[
                "smtp-relay-adapter failing 87.5% of outbound calls with x509 certificate expired",
                "notification-service retry queue grew to 18,400 messages",
            ],
            timeline=[
                TimelineEntry(timestamp="2026-12-09T06:44:00Z", service="smtp-relay-adapter", title="Relay cert expired", description="External SMTP relay TLS cert expired", kind="event", evidence_id="EV-DEP-004"),
                TimelineEntry(timestamp="2026-12-09T06:45:10Z", service="smtp-relay-adapter", title="TLS handshake failure", description="Leaf span failed with x509 expired", kind="trace", evidence_id="EV-DEP-001"),
                TimelineEntry(timestamp="2026-12-09T06:46:00Z", service="smtp-relay-adapter", title="Error rate 87.5%", description="Retry queue depth hit 18,400", kind="metric", evidence_id="EV-DEP-003"),
            ],
            evidence_breakdown={"log": 1, "metric": 1, "trace": 1, "event": 1},
        )
    )
    evidence.extend(inc6_ev)

    # =========================================================================
    # 7. CONFIGURATION REGRESSION (INC-2026-007)
    # =========================================================================
    inc7_ev = [
        EvidenceItem(
            id="EV-CFG-001",
            incident_id="INC-2026-007",
            evidence_type=EvidenceType.EVENT,
            timestamp="2026-12-09T05:10:00Z",
            service="auth-service",
            severity="WARN",
            title="ConfigMap auth-service-config v42 rolled out to production-demo",
            summary="Config update changed JWKS_ISSUER_URI to trailing-slash variant and set JWKS_CACHE_TTL_SEC=0.",
            otel_resource={"service.name": "auth-service"},
            attributes={"configmap_version": "v42", "changed_keys": ["JWKS_ISSUER_URI", "JWKS_CACHE_TTL_SEC"]},
        ),
        EvidenceItem(
            id="EV-CFG-002",
            incident_id="INC-2026-007",
            evidence_type=EvidenceType.LOG,
            timestamp="2026-12-09T05:10:42Z",
            service="auth-service",
            severity="ERROR",
            title="JWT validation rejected: issuer claim mismatch",
            summary="Expected issuer 'https://idp.traceiq.demo/' from ConfigMap v42 but token iss='https://idp.traceiq.demo'.",
            otel_resource={"service.name": "auth-service"},
            attributes={"error.code": "JWT_ISS_MISMATCH", "http.status_code": 401},
        ),
        EvidenceItem(
            id="EV-CFG-003",
            incident_id="INC-2026-007",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T05:11:15Z",
            service="auth-service",
            severity="CRITICAL",
            title="HTTP 401 unauthorized rate jumped from 0.4% to 27.4%",
            summary="Valid user sessions rejected immediately after ConfigMap v42 reload across auth-service pods.",
            metric_name="http.server.status_401_rate",
            metric_value=27.4,
            metric_unit="%",
            baseline_value=0.4,
            otel_resource={"service.name": "auth-service"},
        ),
        EvidenceItem(
            id="EV-CFG-004",
            incident_id="INC-2026-007",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T05:11:30Z",
            service="auth-service",
            severity="WARN",
            title="Uncached JWKS HTTP fetch executed on every request (285ms)",
            summary="JWKS cache miss ratio reached 100% due to JWKS_CACHE_TTL_SEC=0.",
            trace_id="33a19f20c8a440019b12000000000007",
            span_id="b707c8d9e0f12345",
            duration_ms=285.0,
            otel_resource={"service.name": "auth-service"},
            attributes={"jwks.cache_hit": False},
        ),
    ]
    incidents.append(
        IncidentDetail(
            id="INC-2026-007",
            title="Auth Service Token Rejection Spike After ConfigMap v42 Rollout",
            category="Configuration regression",
            severity=Severity.CRITICAL,
            status=IncidentStatus.ACTIVE,
            primary_service="auth-service",
            affected_services=["auth-service", "api-gateway"],
            started_at="2026-12-09T05:10:15Z",
            detected_at="2026-12-09T05:11:00Z",
            summary="27.4% of authenticated API requests failing with HTTP 401 immediately following ConfigMap v42 deployment.",
            impact_statement="Users experiencing sudden session logouts and failed API requests across edge routes.",
            symptoms=[
                "401 rate jumped 68.5x within 75 seconds of ConfigMap v42 rollout",
                "JWT issuer mismatch errors logged on valid tokens",
                "JWKS cache hit rate dropped to 0%",
            ],
            timeline=[
                TimelineEntry(timestamp="2026-12-09T05:10:00Z", service="auth-service", title="ConfigMap v42 deployed", description="Updated JWKS_ISSUER_URI and JWKS_CACHE_TTL_SEC", kind="event", evidence_id="EV-CFG-001"),
                TimelineEntry(timestamp="2026-12-09T05:10:42Z", service="auth-service", title="JWT issuer mismatch errors", description="Valid tokens rejected due to trailing slash mismatch", kind="log", evidence_id="EV-CFG-002"),
                TimelineEntry(timestamp="2026-12-09T05:11:15Z", service="auth-service", title="401 rate hit 27.4%", description="Unauthorized responses spiked across gateway", kind="metric", evidence_id="EV-CFG-003"),
            ],
            evidence_breakdown={"log": 1, "metric": 1, "trace": 1, "event": 1},
        )
    )
    evidence.extend(inc7_ev)

    # =========================================================================
    # 8. INCREASED APPLICATION ERROR RATE (INC-2026-008)
    # =========================================================================
    inc8_ev = [
        EvidenceItem(
            id="EV-ERR-001",
            incident_id="INC-2026-008",
            evidence_type=EvidenceType.EVENT,
            timestamp="2026-12-09T04:20:00Z",
            service="checkout-service",
            severity="WARN",
            title="Release checkout-service:v2.4.0 rolled out to 50% canary traffic",
            summary="Deployment introduced strict promo_code.discount_tier schema parsing without null guard.",
            otel_resource={"service.name": "checkout-service"},
            attributes={"image_tag": "v2.4.0", "canary_weight_pct": 50},
        ),
        EvidenceItem(
            id="EV-ERR-002",
            incident_id="INC-2026-008",
            evidence_type=EvidenceType.METRIC,
            timestamp="2026-12-09T04:22:10Z",
            service="checkout-service",
            severity="CRITICAL",
            title="HTTP 5xx application error rate climbed to 18.6%",
            summary="Server 500 error rate jumped from 0.15% baseline to 18.6% exclusively on v2.4.0 pods.",
            metric_name="http.server.error_5xx_rate",
            metric_value=18.6,
            metric_unit="%",
            baseline_value=0.15,
            otel_resource={"service.name": "checkout-service"},
            attributes={"route": "POST /v1/checkout/apply-promo"},
        ),
        EvidenceItem(
            id="EV-ERR-003",
            incident_id="INC-2026-008",
            evidence_type=EvidenceType.LOG,
            timestamp="2026-12-09T04:22:18Z",
            service="checkout-service",
            severity="ERROR",
            title="Unhandled KeyError: 'discount_tier' in apply_promo_handler (v2.4.0)",
            summary="KeyError: 'discount_tier' when legacy mobile clients submit promo payload without nested tier object.",
            trace_id="22a19f20c8a440019b12000000000008",
            otel_resource={"service.name": "checkout-service", "service.version": "2.4.0"},
            attributes={"exception.type": "KeyError", "missing_field": "discount_tier"},
        ),
        EvidenceItem(
            id="EV-ERR-004",
            incident_id="INC-2026-008",
            evidence_type=EvidenceType.TRACE,
            timestamp="2026-12-09T04:22:20Z",
            service="checkout-service",
            severity="ERROR",
            title="POST /v1/checkout/apply-promo failed with HTTP 500 in 14ms",
            summary="Fast failure inside request validation layer before any payment-service or inventory-service call.",
            trace_id="22a19f20c8a440019b12000000000008",
            span_id="c808d9e0f1a23456",
            duration_ms=14.3,
            otel_resource={"service.name": "checkout-service"},
            attributes={"http.status_code": 500, "client.app_version": "ios-4.18"},
        ),
    ]
    incidents.append(
        IncidentDetail(
            id="INC-2026-008",
            title="Checkout Service 5xx Error Rate Spike (18.6%) After v2.4.0 Canary",
            category="Increased application error rate",
            severity=Severity.HIGH,
            status=IncidentStatus.ACTIVE,
            primary_service="checkout-service",
            affected_services=["checkout-service", "api-gateway"],
            started_at="2026-12-09T04:20:30Z",
            detected_at="2026-12-09T04:22:10Z",
            summary="Unhandled KeyError exceptions on promo code checkout requests after deploying v2.4.0 canary.",
            impact_statement="Nearly 1 in 5 checkout sessions applying promo codes receive HTTP 500.",
            symptoms=[
                "HTTP 5xx rate spiked from 0.15% to 18.6%",
                "KeyError: 'discount_tier' concentrated on v2.4.0 pods",
                "Fails in 14ms before downstream calls",
            ],
            timeline=[
                TimelineEntry(timestamp="2026-12-09T04:20:00Z", service="checkout-service", title="Canary v2.4.0 deployed", description="50% traffic shifted to v2.4.0", kind="event", evidence_id="EV-ERR-001"),
                TimelineEntry(timestamp="2026-12-09T04:22:10Z", service="checkout-service", title="5xx error spike", description="Error rate reached 18.6%", kind="metric", evidence_id="EV-ERR-002"),
                TimelineEntry(timestamp="2026-12-09T04:22:18Z", service="checkout-service", title="KeyError stack trace", description="Missing 'discount_tier' key on legacy payload", kind="log", evidence_id="EV-ERR-003"),
            ],
            evidence_breakdown={"log": 1, "metric": 1, "trace": 1, "event": 1},
        )
    )
    evidence.extend(inc8_ev)

    return incidents, evidence


def build_seeded_payment_investigation() -> InvestigationRecord:
    """One complete, stored payment-service investigation seeded for demo readiness."""
    return InvestigationRecord(
        id="INV-20261209-PAY001",
        incident_id="INC-2026-001",
        incident_title="Payment Service Tail Latency Spike (p99 > 4.8s)",
        status="completed",
        analysis_mode=AnalysisMode.DETERMINISTIC_FALLBACK,
        analysis_label="Deterministic Rule-Based Fallback (Pre-Seeded Demo Baseline)",
        model_used="traceiq-deterministic-rules-v1",
        fallback_reason="Pre-seeded reproducible baseline investigation; run a live investigation to invoke Gemini AI when GEMINI_API_KEY is configured.",
        is_simulated_telemetry=True,
        started_at="2026-12-09T11:05:00Z",
        completed_at="2026-12-09T11:05:01Z",
        duration_ms=842,
        executive_summary=(
            "Baseline correlation of 7 simulated OpenTelemetry signals across payment-service, checkout-service, "
            "ledger-db, and fraud-check-service indicates external PSP gateway timeouts saturating the "
            "payment-service outbound connection pool (98.5% utilization), with secondary lock holding on ledger-db."
        ),
        observed_facts=[
            "[EV-PAY-001] (payment-service) Metric `http.server.request.duration.p99` recorded 4820.0ms vs baseline 210.0ms at 2026-12-09T11:02:00Z.",
            "[EV-PAY-002] (payment-service) Metric `http.client.connection_pool.utilization` recorded 98.5% vs baseline 32.0% at 2026-12-09T11:02:30Z.",
            "[EV-PAY-003] (payment-service) Trace span `Span POST https://psp-gateway.example/v2/charge timed out at 4502ms` lasted 4502.4ms (trace 4bf92f3577b34da6a3ce929d0e0e4736) at 2026-12-09T11:03:12Z.",
            "[EV-PAY-004] (payment-service) LOG [ERROR]: PSP charge call failed after 4500ms timeout; connection pool exhausted. auth_header=Bearer [REDACTED_TOKEN] (2026-12-09T11:03:15Z).",
            "[EV-PAY-005] (ledger-db) Trace span `Held ledger_entries row lock duration increased to 415ms` lasted 415.0ms at 2026-12-09T11:03:18Z.",
            "[EV-PAY-006] (checkout-service) EVENT [WARN]: Checkout gRPC client tripped slow-call-rate threshold (68% > 50% threshold over 60s) (2026-12-09T11:04:00Z).",
            "[EV-PAY-007] (fraud-check-service) Metric `rpc.server.duration.p99` recorded 92.0ms vs baseline 88.0ms at 2026-12-09T11:04:10Z.",
        ],
        hypotheses=[
            Hypothesis(
                id="HYP-1",
                rank=1,
                title="Upstream Payment Gateway Timeouts Exhausting Payment Connection Pool",
                explanation=(
                    "External PSP charge requests are timing out at 4.5s (EV-PAY-003, EV-PAY-004), causing "
                    "outbound HTTP pool exhaustion at 98.5% (EV-PAY-002) and cascading 4.82s p99 latency "
                    "to payment-service (EV-PAY-001) and checkout-service circuit breakers (EV-PAY-006)."
                ),
                affected_service="payment-service",
                confidence_score=0.86,
                confidence_label="High (Investigative Estimate)",
                confidence_rationale=(
                    "Strong convergence across latency metrics, pool utilization, timeout logs, and distributed traces; "
                    "fraud-check-service remained healthy (EV-PAY-007), narrowing the bottleneck to PSP egress."
                ),
                supporting_evidence_ids=["EV-PAY-001", "EV-PAY-002", "EV-PAY-003", "EV-PAY-004", "EV-PAY-006"],
                contradicting_evidence_ids=["EV-PAY-007"],
                rejected_evidence_ids=[],
                missing_evidence=[
                    "External PSP provider status page / synthetic probe latency from another region",
                    "Egress NAT gateway packet drop and DNS lookup latency metrics",
                ],
                suggested_diagnostic_steps=[
                    "Verify external PSP API health status and error rates from an independent synthetic probe (read-only).",
                    "Inspect payment-service egress retry budget and socket timeout values in current deployment config.",
                    "Confirm whether ledger-db transaction boundaries wrap the external PSP HTTP call.",
                ],
            ),
            Hypothesis(
                id="HYP-2",
                rank=2,
                title="Long-Held Ledger Database Row Locks Amplifying Payment Queueing",
                explanation=(
                    "Trace EV-PAY-005 shows ledger_entries row lock duration rising to 415ms while transactions "
                    "wait on external PSP responses, compounding concurrency pressure."
                ),
                affected_service="ledger-db",
                confidence_score=0.51,
                confidence_label="Moderate (Investigative Estimate)",
                confidence_rationale=(
                    "Observed in trace span EV-PAY-005, but magnitude (415ms) explains only ~9% of the 4.82s tail latency."
                ),
                supporting_evidence_ids=["EV-PAY-005", "EV-PAY-001"],
                contradicting_evidence_ids=[],
                rejected_evidence_ids=[],
                missing_evidence=[
                    "PostgreSQL pg_locks and pg_stat_activity snapshot during peak latency window",
                ],
                suggested_diagnostic_steps=[
                    "Inspect read-only wait event breakdown in ledger-db during active payment spikes.",
                    "Review transaction isolation scope around external PSP calls.",
                ],
            ),
        ],
        alternative_explanations=[
            "Regional egress NAT gateway or DNS resolver degradation slowing external HTTPS connections.",
            "TLS handshake renegotiation failures between payment-service and PSP edge endpoints.",
        ],
        uncertainty_notes=[
            "Telemetry is clearly labeled as simulated OpenTelemetry demo data.",
            "External PSP-side telemetry is outside the cluster boundary and requires out-of-band confirmation.",
        ],
        invalid_evidence_flags=[],
        correlation_summary=CorrelationSummary(
            incident_id="INC-2026-001",
            time_window_start="2026-12-09T11:02:00Z",
            time_window_end="2026-12-09T11:04:10Z",
            primary_service="payment-service",
            affected_services=["api-gateway", "checkout-service", "fraud-check-service", "ledger-db", "payment-service"],
            dependency_paths=[
                ["api-gateway", "checkout-service", "payment-service"],
                ["payment-service", "ledger-db"],
                ["payment-service", "fraud-check-service"],
            ],
            evidence_counts={"log": 1, "metric": 3, "trace": 2, "event": 1},
            key_anomalies=[
                "payment-service: `http.server.request.duration.p99` spiked 23.0x above baseline (4820.0ms vs 210.0ms) [EV-PAY-001]",
                "payment-service: `http.client.connection_pool.utilization` spiked 3.1x above baseline (98.5% vs 32.0%) [EV-PAY-002]",
                "payment-service: slow span `Span POST https://psp-gateway.example/v2/charge timed out at 4502ms` took 4502.4ms [EV-PAY-003]",
            ],
            redacted_fields_count=2,
            telemetry_complete=True,
            warnings=[],
        ),
        steps=[
            InvestigationStep(step="Load Incident & Telemetry", status="completed", detail="Loaded INC-2026-001 and 7 telemetry items.", timestamp="2026-12-09T11:05:00Z"),
            InvestigationStep(step="Normalize & Redact Evidence", status="completed", detail="Normalized 7 OTel items; redacted 2 sensitive values.", timestamp="2026-12-09T11:05:00Z"),
            InvestigationStep(step="Correlate Signals & Dependencies", status="completed", detail="Correlated 5 services and 3 dependency paths.", timestamp="2026-12-09T11:05:01Z"),
            InvestigationStep(step="Run Root-Cause Analysis", status="completed", detail="Generated deterministic baseline hypotheses.", timestamp="2026-12-09T11:05:01Z"),
            InvestigationStep(step="Validate Schema & Evidence IDs", status="completed", detail="All 6 cited evidence IDs verified against telemetry store.", timestamp="2026-12-09T11:05:01Z"),
        ],
        review=EngineerReview(
            status=ReviewStatus.CONFIRMED,
            reviewer="maya.patel@sre",
            notes="Verified PSP status page degradation in us-east; confirmed HYP-1 and opened read-only follow-up ticket on ledger-db lock scope.",
            confirmed_hypothesis_id="HYP-1",
            reviewed_at="2026-12-09T11:12:00Z",
        ),
    )


def seed_demo_data(storage: StorageRepository, reset: bool = False) -> dict[str, int]:
    """Populate SQLite storage with reproducible simulated incidents, evidence, topology, and baseline investigation."""
    if reset:
        storage.clear_all()
    else:
        if storage.list_incidents():
            services, _ = storage.list_services()
            return {
                "incidents": len(storage.list_incidents()),
                "evidence": len(storage.list_evidence()),
                "investigations": len(storage.list_investigations()),
                "services": len(services),
            }

    services, edges = build_demo_topology()
    storage.upsert_services(services, edges)

    incidents, evidence_items = build_demo_incidents_and_evidence()
    for inc in incidents:
        storage.upsert_incident(inc)
    storage.upsert_evidence_batch(evidence_items)

    baseline_inv = build_seeded_payment_investigation()
    storage.save_investigation(baseline_inv)

    return {
        "incidents": len(incidents),
        "evidence": len(evidence_items),
        "investigations": 1,
        "services": len(services),
    }
