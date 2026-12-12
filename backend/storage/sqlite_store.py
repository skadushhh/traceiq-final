"""SQLite implementation of the TRACEIQ StorageRepository."""

from __future__ import annotations

from contextlib import contextmanager
import json
import sqlite3
from pathlib import Path
from typing import Iterator, Optional

from backend.models.schemas import (
    EngineerReview,
    EvidenceItem,
    IncidentDetail,
    IncidentSummary,
    InvestigationRecord,
    ReviewStatus,
    ServiceEdge,
    ServiceNode,
    TimelineEntry,
)
from backend.storage.base import StorageRepository


class SQLiteStorage(StorageRepository):
    """Thread-safe local SQLite storage with JSON payload columns."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS services (
                    name TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS service_edges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    target TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS incidents (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    status TEXT NOT NULL,
                    primary_service TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    detected_at TEXT NOT NULL,
                    resolved_at TEXT,
                    summary TEXT NOT NULL,
                    environment TEXT NOT NULL,
                    is_simulated INTEGER NOT NULL DEFAULT 1,
                    affected_services_json TEXT NOT NULL,
                    impact_statement TEXT NOT NULL,
                    symptoms_json TEXT NOT NULL,
                    timeline_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS evidence (
                    id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    evidence_type TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    service TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_evidence_incident ON evidence(incident_id);
                CREATE INDEX IF NOT EXISTS idx_evidence_service ON evidence(service);
                CREATE INDEX IF NOT EXISTS idx_evidence_type ON evidence(evidence_type);

                CREATE TABLE IF NOT EXISTS investigations (
                    id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    analysis_mode TEXT NOT NULL,
                    review_status TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_investigations_incident ON investigations(incident_id);
                """
            )

    def ping(self) -> bool:
        try:
            with self._connect() as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False

    def clear_all(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                DELETE FROM investigations;
                DELETE FROM evidence;
                DELETE FROM incidents;
                DELETE FROM service_edges;
                DELETE FROM services;
                """
            )

    def upsert_services(self, services: list[ServiceNode], edges: list[ServiceEdge]) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM service_edges")
            conn.execute("DELETE FROM services")
            for svc in services:
                conn.execute(
                    "INSERT INTO services (name, payload_json) VALUES (?, ?)",
                    (svc.name, svc.model_dump_json()),
                )
            for edge in edges:
                conn.execute(
                    "INSERT INTO service_edges (source, target, payload_json) VALUES (?, ?, ?)",
                    (edge.source, edge.target, edge.model_dump_json()),
                )

    def list_services(self) -> tuple[list[ServiceNode], list[ServiceEdge]]:
        with self._connect() as conn:
            svc_rows = conn.execute("SELECT payload_json FROM services ORDER BY name ASC").fetchall()
            edge_rows = conn.execute("SELECT payload_json FROM service_edges ORDER BY id ASC").fetchall()
        services = [ServiceNode.model_validate_json(row["payload_json"]) for row in svc_rows]
        edges = [ServiceEdge.model_validate_json(row["payload_json"]) for row in edge_rows]
        return services, edges

    def upsert_incident(self, incident: IncidentDetail) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO incidents (
                    id, title, category, severity, status, primary_service,
                    started_at, detected_at, resolved_at, summary, environment,
                    is_simulated, affected_services_json, impact_statement,
                    symptoms_json, timeline_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    incident.id,
                    incident.title,
                    incident.category,
                    incident.severity.value,
                    incident.status.value,
                    incident.primary_service,
                    incident.started_at,
                    incident.detected_at,
                    incident.resolved_at,
                    incident.summary,
                    incident.environment,
                    1 if incident.is_simulated else 0,
                    json.dumps(incident.affected_services),
                    incident.impact_statement,
                    json.dumps(incident.symptoms),
                    json.dumps([t.model_dump() for t in incident.timeline]),
                ),
            )

    def _incident_counts(self, conn: sqlite3.Connection) -> tuple[dict[str, int], dict[str, int], dict[str, str]]:
        ev_counts = {
            row["incident_id"]: row["cnt"]
            for row in conn.execute(
                "SELECT incident_id, COUNT(*) AS cnt FROM evidence GROUP BY incident_id"
            ).fetchall()
        }
        inv_counts = {
            row["incident_id"]: row["cnt"]
            for row in conn.execute(
                "SELECT incident_id, COUNT(*) AS cnt FROM investigations GROUP BY incident_id"
            ).fetchall()
        }
        latest_reviews: dict[str, str] = {}
        for row in conn.execute(
            """
            SELECT incident_id, review_status
            FROM investigations
            ORDER BY completed_at DESC
            """
        ).fetchall():
            if row["incident_id"] not in latest_reviews:
                latest_reviews[row["incident_id"]] = row["review_status"]
        return ev_counts, inv_counts, latest_reviews

    def list_incidents(
        self,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        service: Optional[str] = None,
        search: Optional[str] = None,
    ) -> list[IncidentSummary]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM incidents ORDER BY started_at DESC").fetchall()
            ev_counts, inv_counts, latest_reviews = self._incident_counts(conn)

        results: list[IncidentSummary] = []
        severity_q = severity.strip().lower() if severity else None
        status_q = status.strip().lower() if status else None
        service_q = service.strip().lower() if service else None
        search_q = search.strip().lower() if search else None

        for row in rows:
            affected = json.loads(row["affected_services_json"])
            if severity_q and row["severity"].lower() != severity_q:
                continue
            if status_q and row["status"].lower() != status_q:
                continue
            if service_q:
                all_services = [row["primary_service"].lower(), *[s.lower() for s in affected]]
                if service_q not in all_services:
                    continue
            if search_q:
                haystack = " ".join(
                    [
                        row["id"],
                        row["title"],
                        row["category"],
                        row["primary_service"],
                        row["summary"],
                        " ".join(affected),
                    ]
                ).lower()
                if search_q not in haystack:
                    continue

            latest_review = latest_reviews.get(row["id"])
            results.append(
                IncidentSummary(
                    id=row["id"],
                    title=row["title"],
                    category=row["category"],
                    severity=row["severity"],
                    status=row["status"],
                    primary_service=row["primary_service"],
                    affected_services=affected,
                    started_at=row["started_at"],
                    detected_at=row["detected_at"],
                    resolved_at=row["resolved_at"],
                    summary=row["summary"],
                    environment=row["environment"],
                    is_simulated=bool(row["is_simulated"]),
                    evidence_count=ev_counts.get(row["id"], 0),
                    investigation_count=inv_counts.get(row["id"], 0),
                    latest_review_status=ReviewStatus(latest_review) if latest_review else None,
                )
            )
        return results

    def get_incident(self, incident_id: str) -> Optional[IncidentDetail]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
            if not row:
                return None
            ev_counts, inv_counts, latest_reviews = self._incident_counts(conn)
            breakdown_rows = conn.execute(
                """
                SELECT evidence_type, COUNT(*) AS cnt
                FROM evidence
                WHERE incident_id = ?
                GROUP BY evidence_type
                """,
                (incident_id,),
            ).fetchall()

        breakdown = {"log": 0, "metric": 0, "trace": 0, "event": 0}
        for b_row in breakdown_rows:
            breakdown[b_row["evidence_type"]] = b_row["cnt"]

        latest_review = latest_reviews.get(incident_id)
        return IncidentDetail(
            id=row["id"],
            title=row["title"],
            category=row["category"],
            severity=row["severity"],
            status=row["status"],
            primary_service=row["primary_service"],
            affected_services=json.loads(row["affected_services_json"]),
            started_at=row["started_at"],
            detected_at=row["detected_at"],
            resolved_at=row["resolved_at"],
            summary=row["summary"],
            environment=row["environment"],
            is_simulated=bool(row["is_simulated"]),
            evidence_count=ev_counts.get(incident_id, 0),
            investigation_count=inv_counts.get(incident_id, 0),
            latest_review_status=ReviewStatus(latest_review) if latest_review else None,
            impact_statement=row["impact_statement"],
            symptoms=json.loads(row["symptoms_json"]),
            timeline=[TimelineEntry.model_validate(item) for item in json.loads(row["timeline_json"])],
            evidence_breakdown=breakdown,
        )

    def upsert_evidence_batch(self, items: list[EvidenceItem]) -> None:
        with self._connect() as conn:
            for item in items:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO evidence (
                        id, incident_id, evidence_type, timestamp, service,
                        severity, title, summary, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item.id,
                        item.incident_id,
                        item.evidence_type.value,
                        item.timestamp,
                        item.service,
                        item.severity,
                        item.title,
                        item.summary,
                        item.model_dump_json(),
                    ),
                )

    def _evidence_hypothesis_links(self, conn: sqlite3.Connection) -> dict[str, list[str]]:
        links: dict[str, set[str]] = {}
        rows = conn.execute("SELECT payload_json FROM investigations").fetchall()
        for row in rows:
            inv = InvestigationRecord.model_validate_json(row["payload_json"])
            for hyp in inv.hypotheses:
                tag = f"{inv.id}:{hyp.id}"
                for ev_id in hyp.supporting_evidence_ids + hyp.contradicting_evidence_ids:
                    links.setdefault(ev_id, set()).add(tag)
        return {k: sorted(v) for k, v in links.items()}

    def list_evidence(
        self,
        incident_id: Optional[str] = None,
        evidence_type: Optional[str] = None,
        service: Optional[str] = None,
        search: Optional[str] = None,
    ) -> list[EvidenceItem]:
        clauses: list[str] = []
        params: list[str] = []
        if incident_id:
            clauses.append("incident_id = ?")
            params.append(incident_id)
        if evidence_type:
            clauses.append("evidence_type = ?")
            params.append(evidence_type.strip().lower())
        if service:
            clauses.append("LOWER(service) = ?")
            params.append(service.strip().lower())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT payload_json FROM evidence {where_sql} ORDER BY timestamp ASC, id ASC",
                params,
            ).fetchall()
            links = self._evidence_hypothesis_links(conn)

        search_q = search.strip().lower() if search else None
        results: list[EvidenceItem] = []
        for row in rows:
            item = EvidenceItem.model_validate_json(row["payload_json"])
            if search_q:
                haystack = " ".join(
                    [
                        item.id,
                        item.incident_id,
                        item.service,
                        item.title,
                        item.summary,
                        item.trace_id or "",
                        item.metric_name or "",
                        json.dumps(item.attributes),
                    ]
                ).lower()
                if search_q not in haystack:
                    continue
            item.linked_hypothesis_ids = links.get(item.id, [])
            results.append(item)
        return results

    def save_investigation(self, record: InvestigationRecord) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO investigations (
                    id, incident_id, started_at, completed_at, duration_ms,
                    analysis_mode, review_status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.incident_id,
                    record.started_at,
                    record.completed_at,
                    record.duration_ms,
                    record.analysis_mode.value,
                    record.review.status.value,
                    record.model_dump_json(),
                ),
            )

    def list_investigations(self, incident_id: Optional[str] = None) -> list[InvestigationRecord]:
        with self._connect() as conn:
            if incident_id:
                rows = conn.execute(
                    "SELECT payload_json FROM investigations WHERE incident_id = ? ORDER BY completed_at DESC",
                    (incident_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT payload_json FROM investigations ORDER BY completed_at DESC"
                ).fetchall()
        return [InvestigationRecord.model_validate_json(row["payload_json"]) for row in rows]

    def get_investigation(self, investigation_id: str) -> Optional[InvestigationRecord]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM investigations WHERE id = ?",
                (investigation_id,),
            ).fetchone()
        if not row:
            return None
        return InvestigationRecord.model_validate_json(row["payload_json"])

    def update_investigation_review(
        self, investigation_id: str, review: EngineerReview
    ) -> Optional[InvestigationRecord]:
        existing = self.get_investigation(investigation_id)
        if not existing:
            return None
        existing.review = review
        self.save_investigation(existing)
        return existing
