from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import CommunityReport, ReportVote, User
from ..schemas import ReportIn
from ..security import current_user

router = APIRouter(prefix="/reports", tags=["community"])


def out(r: CommunityReport):
    return {"id": r.id, "kind": r.kind, "content": r.content, "category": r.category, "description": r.description,
            "status": r.status, "upvotes": r.upvotes, "created_at": r.created_at.isoformat()}


@router.post("", status_code=201)
def submit(body: ReportIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if db.query(CommunityReport).filter(CommunityReport.user_id == user.id, CommunityReport.status == "pending").count() >= 20:
        raise HTTPException(429, "Too many pending reports; wait for moderation.")
    r = CommunityReport(user_id=user.id, kind=body.kind, content=body.content.strip(), category=body.category, description=body.description.strip())
    db.add(r); db.commit(); db.refresh(r)
    return out(r)


@router.get("")
def feed(db: Session = Depends(get_db), limit: int = 50):
    """Public community alert feed: only moderator-approved reports."""
    rows = db.query(CommunityReport).filter(CommunityReport.status == "approved").order_by(CommunityReport.upvotes.desc(), CommunityReport.id.desc()).limit(min(limit, 100)).all()
    return [out(r) for r in rows]


@router.get("/mine")
def mine(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [out(r) for r in db.query(CommunityReport).filter(CommunityReport.user_id == user.id).order_by(CommunityReport.id.desc()).all()]


@router.post("/{report_id}/upvote")
def upvote(report_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    r = db.get(CommunityReport, report_id)
    if not r or r.status != "approved":
        raise HTTPException(404, "Report not found")
    db.add(ReportVote(user_id=user.id, report_id=report_id))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Already upvoted")
    r.upvotes += 1
    db.commit()
    return out(r)
