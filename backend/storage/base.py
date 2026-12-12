"""Abstract repository interface so SQLite can be swapped cleanly for PostgreSQL."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from backend.models.schemas import (
    EngineerReview,
    EvidenceItem,
    IncidentDetail,
    IncidentSummary,
    InvestigationRecord,
    ServiceEdge,
    ServiceNode,
)


class StorageRepository(ABC):
    @abstractmethod
    def initialize(self) -> None:
        """Create schema tables if they do not exist."""

    @abstractmethod
    def ping(self) -> bool:
        """Verify storage connectivity."""

    @abstractmethod
    def clear_all(self) -> None:
        """Remove all stored rows (used for demo reset and test isolation)."""

    @abstractmethod
    def upsert_services(self, services: list[ServiceNode], edges: list[ServiceEdge]) -> None:
        """Persist service catalog and dependency edges."""

    @abstractmethod
    def list_services(self) -> tuple[list[ServiceNode], list[ServiceEdge]]:
        """Return service nodes and dependency edges."""

    @abstractmethod
    def upsert_incident(self, incident: IncidentDetail) -> None:
        """Create or update an incident record."""

    @abstractmethod
    def list_incidents(
        self,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        service: Optional[str] = None,
        search: Optional[str] = None,
    ) -> list[IncidentSummary]:
        """List incidents with optional filters."""

    @abstractmethod
    def get_incident(self, incident_id: str) -> Optional[IncidentDetail]:
        """Retrieve a full incident detail record."""

    @abstractmethod
    def upsert_evidence_batch(self, items: list[EvidenceItem]) -> None:
        """Persist normalized evidence items."""

    @abstractmethod
    def list_evidence(
        self,
        incident_id: Optional[str] = None,
        evidence_type: Optional[str] = None,
        service: Optional[str] = None,
        search: Optional[str] = None,
    ) -> list[EvidenceItem]:
        """Query evidence items with filters and linked hypothesis references."""

    @abstractmethod
    def save_investigation(self, record: InvestigationRecord) -> None:
        """Persist a completed investigation."""

    @abstractmethod
    def list_investigations(self, incident_id: Optional[str] = None) -> list[InvestigationRecord]:
        """List investigations ordered newest first."""

    @abstractmethod
    def get_investigation(self, investigation_id: str) -> Optional[InvestigationRecord]:
        """Fetch an investigation by ID."""

    @abstractmethod
    def update_investigation_review(
        self, investigation_id: str, review: EngineerReview
    ) -> Optional[InvestigationRecord]:
        """Update the engineer review block on an existing investigation."""
