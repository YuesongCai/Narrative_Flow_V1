from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import (
    FeedItemRead,
    FollowRequest,
    NarrativeCreate,
    NarrativeEventRead,
    NarrativeRead,
    NarrativeSummary,
)
from ..services import feed as feed_service
from ..services import follows as follow_service
from ..services import narratives as svc

router = APIRouter(prefix="/narratives", tags=["narratives"])


@router.get("", response_model=list[NarrativeSummary])
def list_(
    db: Session = Depends(get_db),
    limit: int = Query(50, le=200),
    source_type: str | None = None,
    stage: str | None = None,
):
    return svc.list_narratives(db, limit=limit, source_type=source_type, stage=stage)


@router.post("", response_model=NarrativeRead)
def create_(payload: NarrativeCreate, db: Session = Depends(get_db)):
    try:
        narrative = svc.find_or_create(db, payload.query)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    db.commit()
    db.refresh(narrative)
    return narrative


@router.get("/search", response_model=list[NarrativeSummary])
def search_(q: str, db: Session = Depends(get_db), limit: int = Query(20, le=100)):
    return svc.search_narratives(db, q, limit=limit)


@router.get("/{narrative_id}", response_model=NarrativeRead)
def get_(narrative_id: str, db: Session = Depends(get_db)):
    n = svc.get_narrative(db, narrative_id)
    if not n:
        n = svc.get_narrative_by_slug(db, narrative_id)
    if not n:
        raise HTTPException(status_code=404, detail="narrative not found")
    return n


@router.get("/{narrative_id}/items", response_model=list[FeedItemRead])
def items_(narrative_id: str, db: Session = Depends(get_db), limit: int = Query(50, le=200)):
    n = svc.get_narrative(db, narrative_id)
    if not n:
        raise HTTPException(status_code=404, detail="narrative not found")
    return feed_service.list_items_for_narrative(db, narrative_id, limit=limit)


@router.get("/{narrative_id}/events", response_model=list[NarrativeEventRead])
def events_(narrative_id: str, db: Session = Depends(get_db), limit: int = Query(50, le=200)):
    return feed_service.list_events_for_narrative(db, narrative_id, limit=limit)


@router.post("/{narrative_id}/resynthesize", response_model=NarrativeRead)
def resynth_(narrative_id: str, db: Session = Depends(get_db)):
    n = svc.get_narrative(db, narrative_id)
    if not n:
        raise HTTPException(status_code=404, detail="narrative not found")
    svc.resynthesize(db, n)
    db.commit()
    db.refresh(n)
    return n


@router.post("/{narrative_id}/follow")
def follow_(narrative_id: str, payload: FollowRequest, db: Session = Depends(get_db)):
    if payload.narrative_id != narrative_id:
        raise HTTPException(status_code=400, detail="narrative_id mismatch")
    follow_service.follow(db, payload.user_id, narrative_id)
    db.commit()
    return {"ok": True}


@router.delete("/{narrative_id}/follow")
def unfollow_(narrative_id: str, user_id: str, db: Session = Depends(get_db)):
    ok = follow_service.unfollow(db, user_id, narrative_id)
    db.commit()
    return {"ok": ok}
