"""Comprehensive backend API and investigation engine tests for TRACEIQ."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.engine.gemini_client import GeminiInvestigatorClient, GeminiUnavailableError
from backend.main import create_app
from backend.models.schemas import (
    IncidentDetail,
    IncidentStatus,
    RawAIAnalysisPayload,
    RawHypothesisOutput,
    Severity,
)
from backend.storage.sqlite_store import SQLiteStorage
from backend.telemetry.redactor import SecretRedactor


class FakeGeminiValidClient(GeminiInvestigatorClient):
    """Mock Gemini client returning valid structured output with real + fake evidence IDs."""

    def __init__(self, cfg: Settings, payload: RawAIAnalysisPayload) -> None:
        super().__init__(cfg)
        self._payload = payload
        self.last_context: dict | None = None

    def analyze(self, context_payload: dict) -> RawAIAnalysisPayload:
        self.last_context = context_payload
        return self._payload


class FakeGeminiErrorClient(GeminiInvestigatorClient):
    """Mock Gemini client simulating quota/network outage."""

    def analyze(self, context_payload: dict) -> RawAIAnalysisPayload:
        raise GeminiUnavailableError("429 RESOURCE_EXHAUSTED: simulated quota limit")


def test_health_endpoint(client: TestClient) -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["app"] == "TRACEIQ"
    assert data["database_connected"] is True
    assert data["read_only_mode"] is True
    assert data["gemini_configured"] is False
    assert data["active_analysis_mode"] == "deterministic_fallback"


def test_incident_listing_and_filters(client: TestClient) -> None:
    res = client.get("/api/incidents")
    assert res.status_code == 200
    incidents = res.json()
    assert len(incidents) == 8
    categories = {inc["category"] for inc in incidents}
    assert "Payment service latency" in categories
    assert "Database response delay" in categories
    assert "Service unavailable" in categories
    assert "CPU exhaustion" in categories
    assert "Memory exhaustion" in categories
    assert "Failed service dependency" in categories
    assert "Configuration regression" in categories
    assert "Increased application error rate" in categories

    crit = client.get("/api/incidents", params={"severity": "critical"}).json()
    assert len(crit) >= 3
    assert all(inc["severity"] == "critical" for inc in crit)

    searched = client.get("/api/incidents", params={"search": "ConfigMap"}).json()
    assert len(searched) == 1
    assert searched[0]["id"] == "INC-2026-007"


def test_incident_details_and_not_found(client: TestClient) -> None:
    res = client.get("/api/incidents/INC-2026-001")
    assert res.status_code == 200
    detail = res.json()
    assert detail["id"] == "INC-2026-001"
    assert detail["primary_service"] == "payment-service"
    assert detail["is_simulated"] is True
    assert len(detail["timeline"]) >= 3
    assert detail["evidence_breakdown"]["metric"] >= 2

    missing = client.get("/api/incidents/INC-DOES-NOT-EXIST")
    assert missing.status_code == 404


def test_evidence_retrieval_and_filters(client: TestClient) -> None:
    res = client.get("/api/incidents/INC-2026-001/evidence")
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 7
    assert all(item["is_simulated"] is True for item in items)
    # Seeded payment investigation links EV-PAY-001 to HYP-1
    pay001 = next(item for item in items if item["id"] == "EV-PAY-001")
    assert any("HYP-1" in tag for tag in pay001["linked_hypothesis_ids"])

    traces_only = client.get("/api/incidents/INC-2026-001/evidence", params={"type": "trace"})
    assert traces_only.status_code == 200
    assert len(traces_only.json()) == 2

    invalid_type = client.get("/api/incidents/INC-2026-001/evidence", params={"type": "invalid_kind"})
    assert invalid_type.status_code == 422

    missing_inc = client.get("/api/incidents/INC-9999/evidence")
    assert missing_inc.status_code == 404


def test_investigation_creation_and_gemini_unavailable_fallback(client: TestClient) -> None:
    res = client.post(
        "/api/investigations",
        json={"incident_id": "INC-2026-002", "requested_by": "test-sre"},
    )
    assert res.status_code == 201
    inv = res.json()
    assert inv["incident_id"] == "INC-2026-002"
    assert inv["analysis_mode"] == "deterministic_fallback"
    assert "Fallback" in inv["analysis_label"]
    assert inv["fallback_reason"] is not None
    assert len(inv["hypotheses"]) >= 1
    assert inv["invalid_evidence_flags"] == []
    assert inv["duration_ms"] >= 1
    assert len(inv["observed_facts"]) >= 5
    # Verify persistence via GET
    fetched = client.get(f"/api/investigations/{inv['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == inv["id"]


def test_gemini_quota_error_triggers_graceful_fallback(tmp_path: Path) -> None:
    cfg = Settings(gemini_api_key="fake-configured-key", db_path=str(tmp_path / "quota.db"))
    storage = SQLiteStorage(cfg.db_path)
    app = create_app(cfg=cfg, storage=storage, gemini_client=FakeGeminiErrorClient(cfg), auto_seed=True)
    with TestClient(app) as tc:
        res = tc.post("/api/investigations", json={"incident_id": "INC-2026-004"})
        assert res.status_code == 201
        data = res.json()
        assert data["analysis_mode"] == "deterministic_fallback"
        assert "RESOURCE_EXHAUSTED" in data["fallback_reason"]
        assert len(data["hypotheses"]) >= 1
        assert len(data["hypotheses"][0]["supporting_evidence_ids"]) >= 1


def test_invalid_evidence_references_rejected_and_secrets_redacted(tmp_path: Path) -> None:
    cfg = Settings(gemini_api_key="fake-configured-key", db_path=str(tmp_path / "invalid_ev.db"))
    storage = SQLiteStorage(cfg.db_path)
    fabricated_payload = RawAIAnalysisPayload(
        executive_summary="AI-generated summary testing evidence verification.",
        hypotheses=[
            RawHypothesisOutput(
                title="PSP Gateway Timeout Causing Pool Saturation",
                explanation="Observed pool exhaustion and timeout traces in payment-service.",
                affected_service="payment-service",
                confidence_score=0.9,
                confidence_rationale="High correlation across traces and metrics.",
                supporting_evidence_ids=["EV-PAY-001", "EV-FABRICATED-999"],
                contradicting_evidence_ids=["EV-FAKE-CONTRA-1"],
                missing_evidence=["PSP provider status page"],
                suggested_diagnostic_steps=["Inspect PSP timeout configuration (read-only)."],
            )
        ],
        alternative_explanations=["Egress NAT congestion"],
        uncertainty_notes=["Requires external PSP confirmation."],
    )
    fake_gemini = FakeGeminiValidClient(cfg, fabricated_payload)
    app = create_app(cfg=cfg, storage=storage, gemini_client=fake_gemini, auto_seed=True)

    with TestClient(app) as tc:
        res = tc.post("/api/investigations", json={"incident_id": "INC-2026-001"})
        assert res.status_code == 201
        inv = res.json()
        assert inv["analysis_mode"] == "gemini_ai"
        hyp = inv["hypotheses"][0]
        assert hyp["supporting_evidence_ids"] == ["EV-PAY-001"]
        assert "EV-FABRICATED-999" in hyp["rejected_evidence_ids"]
        assert "EV-FAKE-CONTRA-1" in hyp["rejected_evidence_ids"]
        assert len(inv["invalid_evidence_flags"]) == 2
        # Confidence must be penalized after rejecting fabricated evidence
        assert hyp["confidence_score"] < 0.9

        # Verify secret redaction before Gemini received context
        assert fake_gemini.last_context is not None
        context_str = str(fake_gemini.last_context)
        assert "sk_live_demo998877665544332211" not in context_str
        assert "demo_secret_token_should_be_redacted" not in context_str
        assert "[REDACTED" in context_str
        assert inv["correlation_summary"]["redacted_fields_count"] >= 2


def test_engineer_review_workflow(client: TestClient) -> None:
    created = client.post("/api/investigations", json={"incident_id": "INC-2026-007"}).json()
    inv_id = created["id"]
    hyp_id = created["hypotheses"][0]["id"]

    # Confirm valid hypothesis
    review_res = client.post(
        f"/api/investigations/{inv_id}/review",
        json={
            "status": "confirmed",
            "reviewer": "alex.rivera@sre",
            "notes": "Verified ConfigMap v42 diff matches JWT issuer mismatch.",
            "confirmed_hypothesis_id": hyp_id,
        },
    )
    assert review_res.status_code == 200
    reviewed = review_res.json()
    assert reviewed["review"]["status"] == "confirmed"
    assert reviewed["review"]["reviewer"] == "alex.rivera@sre"
    assert reviewed["review"]["confirmed_hypothesis_id"] == hyp_id
    assert reviewed["review"]["reviewed_at"] is not None

    # Invalid hypothesis ID must be rejected
    bad_hyp = client.post(
        f"/api/investigations/{inv_id}/review",
        json={
            "status": "confirmed",
            "reviewer": "alex.rivera@sre",
            "confirmed_hypothesis_id": "HYP-999",
        },
    )
    assert bad_hyp.status_code == 422

    # Pending status cannot be submitted as a review decision
    bad_status = client.post(
        f"/api/investigations/{inv_id}/review",
        json={"status": "pending", "reviewer": "alex.rivera@sre"},
    )
    assert bad_status.status_code == 422


def test_missing_telemetry_incident_handled_honestly(tmp_path: Path) -> None:
    cfg = Settings(gemini_api_key="", db_path=str(tmp_path / "missing_tel.db"))
    storage = SQLiteStorage(cfg.db_path)
    app = create_app(cfg=cfg, storage=storage, auto_seed=True)
    with TestClient(app) as tc:
        storage.upsert_incident(
            IncidentDetail(
                id="INC-EMPTY-001",
                title="Synthetic Alert With Missing Telemetry",
                category="Unknown anomaly",
                severity=Severity.MEDIUM,
                status=IncidentStatus.ACTIVE,
                primary_service="checkout-service",
                affected_services=["checkout-service"],
                started_at="2026-12-09T12:00:00Z",
                detected_at="2026-12-09T12:01:00Z",
                summary="Alert fired with zero ingested OTel logs/metrics/traces.",
                impact_statement="Unknown customer impact due to telemetry gap.",
                symptoms=["External synthetic ping timed out"],
                timeline=[],
                evidence_breakdown={"log": 0, "metric": 0, "trace": 0, "event": 0},
            )
        )
        res = tc.post("/api/investigations", json={"incident_id": "INC-EMPTY-001"})
        assert res.status_code == 201
        inv = res.json()
        assert inv["correlation_summary"]["telemetry_complete"] is False
        assert len(inv["correlation_summary"]["warnings"]) >= 4
        assert inv["hypotheses"][0]["confidence_score"] <= 0.25
        assert inv["hypotheses"][0]["supporting_evidence_ids"] == []
        assert len(inv["hypotheses"][0]["missing_evidence"]) >= 3


def test_invalid_requests_return_clean_errors(client: TestClient) -> None:
    # Nonexistent incident
    r1 = client.post("/api/investigations", json={"incident_id": "INC-NOPE-404"})
    assert r1.status_code == 404

    # Extra forbidden field
    r2 = client.post(
        "/api/investigations",
        json={"incident_id": "INC-2026-001", "auto_restart_pods": True},
    )
    assert r2.status_code == 422

    # Nonexistent investigation
    r3 = client.get("/api/investigations/INV-NOT-FOUND")
    assert r3.status_code == 404

    # Review on nonexistent investigation
    r4 = client.post(
        "/api/investigations/INV-NOT-FOUND/review",
        json={"status": "rejected", "reviewer": "sre"},
    )
    assert r4.status_code == 404


def test_services_metrics_settings_and_demo_reset(client: TestClient) -> None:
    svc_res = client.get("/api/services")
    assert svc_res.status_code == 200
    svc_data = svc_res.json()
    assert svc_data["is_simulated"] is True
    assert len(svc_data["services"]) >= 12
    assert len(svc_data["edges"]) >= 12

    summary = client.get("/api/metrics/summary").json()
    assert summary["total_incidents"] == 8
    assert summary["investigations_completed"] == 1
    assert summary["average_investigation_duration_ms"] == 842.0

    # Create another investigation, verify average updates dynamically
    client.post("/api/investigations", json={"incident_id": "INC-2026-005"})
    summary2 = client.get("/api/metrics/summary").json()
    assert summary2["investigations_completed"] == 2
    assert summary2["average_investigation_duration_ms"] is not None

    settings_res = client.get("/api/settings").json()
    assert settings_res["read_only_mode"] is True
    assert settings_res["automated_remediation_enabled"] is False
    assert all(item["connected"] is False for item in settings_res["telemetry_integrations"])

    # Demo reset restores clean baseline of 8 incidents & 1 pre-seeded investigation
    reset_res = client.post("/api/demo/reset")
    assert reset_res.status_code == 200
    reset_data = reset_res.json()
    assert reset_data["incidents_seeded"] == 8
    assert reset_data["investigations_seeded"] == 1

    summary3 = client.get("/api/metrics/summary").json()
    assert summary3["investigations_completed"] == 1


def test_secret_redactor_directly() -> None:
    raw = "postgres://admin:SuperSecretPass123@db.internal:5432/prod token=abc123xyz contact=ops@corp.io"
    redacted, count = SecretRedactor.redact_string(raw)
    assert "SuperSecretPass123" not in redacted
    assert "abc123xyz" not in redacted
    assert "ops@corp.io" not in redacted
    assert count >= 3
