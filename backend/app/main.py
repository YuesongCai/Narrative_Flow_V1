"""FastAPI entry point."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import feed as feed_api
from .api import health as health_api
from .api import narratives as narratives_api
from .api import users as users_api
from .config import get_settings
from .db import init_db
from .workers.scheduler import build_scheduler

logging.basicConfig(
    level=get_settings().log_level,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
log = logging.getLogger("narrativeflow")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler = build_scheduler()
    if get_settings().env != "test":
        scheduler.start()
        log.info("scheduler started")
    app.state.scheduler = scheduler
    try:
        yield
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="NarrativeFlow API",
        version="0.1.0",
        description="Narrative-driven investment intelligence — backend.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_api.router)
    app.include_router(feed_api.router)
    app.include_router(narratives_api.router)
    app.include_router(users_api.router)
    return app


app = create_app()
