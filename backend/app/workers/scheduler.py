"""APScheduler-based background pipeline runner.

V0 uses the in-process AsyncIOScheduler — fine for a single FastAPI
worker. Production should:
- swap to Celery Beat / k8s CronJob (no code change to the run_*
  functions; just call them from a Celery task).
- run multiple workers; protect with an advisory lock if the DB is shared.
"""
from __future__ import annotations

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from ..config import get_settings
from ..db import session_scope
from ..services import pipeline

log = logging.getLogger(__name__)


def _ingest_job() -> None:
    with session_scope() as db:
        pipeline.run_ingest(db)


def _tag_job() -> None:
    with session_scope() as db:
        pipeline.run_tagging(db)


def _resynth_job() -> None:
    with session_scope() as db:
        pipeline.run_resynthesis(db, limit=3)


def build_scheduler() -> AsyncIOScheduler:
    s = get_settings()
    sched = AsyncIOScheduler(timezone="UTC")
    sched.add_job(_ingest_job, "interval", seconds=s.ingest_interval_seconds, id="ingest", max_instances=1)
    sched.add_job(_tag_job, "interval", seconds=max(60, s.ingest_interval_seconds // 2), id="tag", max_instances=1)
    sched.add_job(_resynth_job, "interval", seconds=s.synthesis_interval_seconds, id="resynth", max_instances=1)
    return sched
