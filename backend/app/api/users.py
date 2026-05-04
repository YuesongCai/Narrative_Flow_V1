"""Minimal user-board endpoint. Auth is stubbed in V0 — `user_id` is a
client-supplied string. Real auth (JWT / WeChat OpenID) plugs in here
without changing downstream services."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import NarrativeSummary
from ..services import follows as follow_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/{user_id}/board", response_model=list[NarrativeSummary])
def board(user_id: str, db: Session = Depends(get_db)):
    return follow_service.list_follows(db, user_id)
