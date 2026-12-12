"""FastAPI application entrypoint for TRACEIQ."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router as api_router
from backend.config import Settings, settings as default_settings
from backend.engine.gemini_client import GeminiInvestigatorClient
from backend.engine.investigator import InvestigationEngine
from backend.storage.base import StorageRepository
from backend.storage.sqlite_store import SQLiteStorage
from backend.telemetry.demo_seed import seed_demo_data


def create_app(
    cfg: Optional[Settings] = None,
    storage: Optional[StorageRepository] = None,
    gemini_client: Optional[GeminiInvestigatorClient] = None,
    auto_seed: bool = True,
) -> FastAPI:
    active_cfg = cfg or default_settings
    active_storage = storage or SQLiteStorage(active_cfg.db_path)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        active_storage.initialize()
        if auto_seed:
            seed_demo_data(active_storage, reset=False)
        yield

    application = FastAPI(
        title="TRACEIQ API",
        description=(
            "AI-Powered Root Cause Investigation for Cloud-Native Systems — "
            "From Cloud Incidents to Evidence-Backed Answers (CODE RED 2026 — Challenge 02)."
        ),
        version=active_cfg.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=active_cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.state.settings = active_cfg
    application.state.storage = active_storage
    application.state.engine = InvestigationEngine(
        storage=active_storage,
        cfg=active_cfg,
        gemini_client=gemini_client,
    )

    application.include_router(api_router)

    @application.get("/", tags=["Root"])
    def root_info() -> dict[str, str]:
        return {
            "project": active_cfg.app_name,
            "title": active_cfg.app_title,
            "tagline": "From Cloud Incidents to Evidence-Backed Answers.",
            "challenge": active_cfg.challenge_tag,
            "docs": "/docs",
            "health": "/api/health",
        }

    return application


app = create_app()
