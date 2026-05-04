from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import FeedItemRead
from ..services import feed as feed_service
from ..services import pipeline as pipeline_service

router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("", response_model=list[FeedItemRead])
def list_feed(
    db: Session = Depends(get_db),
    limit: int = Query(50, le=200),
    source: str | None = None,
):
    return feed_service.list_raw_feed(db, limit=limit, source=source)


@router.post("/ingest")
def trigger_ingest(db: Session = Depends(get_db)):
    """Manually trigger a public-feed pull. Useful for dev / cron."""
    new_count = pipeline_service.run_ingest(db)
    db.commit()
    return {"new_items": new_count}


@router.post("/cycle")
def trigger_full_cycle(db: Session = Depends(get_db)):
    """Run ingest → tag → resynth in one shot."""
    result = pipeline_service.run_full_cycle(db)
    db.commit()
    return result
