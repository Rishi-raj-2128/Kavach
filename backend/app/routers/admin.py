from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..allowlist import is_allowlisted, registered_domain
from ..db import get_db
from ..features import parse
from ..models import CommunityReport, ThreatBlacklist, User
from ..routers.reports import out
from ..security import admin_user

router = APIRouter(prefix="/admin", tags=["admin"])


def indicator_for(r: CommunityReport) -> str | None:
    if r.kind == "url":
        _, _, host = parse(r.content)
        if not host:
            raise HTTPException(400, "Report URL is not parseable")
        return registered_domain(host) if "." in host else None
    if r.kind == "upi":
        v = r.content.strip().lower()
        if "upi://" in v:
            from urllib.parse import urlparse, parse_qs
            v = (parse_qs(urlparse(v).query).get("pa") or [""])[0].lower()
        return v or None
    return None  # SMS text reports are informational only


@router.get("/reports")
def pending(status: str = "pending", db: Session = Depends(get_db), _: User = Depends(admin_user)):
    rows = db.query(CommunityReport).filter(CommunityReport.status == status).order_by(CommunityReport.id).all()
    return [out(r) for r in rows]


@router.post("/reports/{rid}/approve")
def approve(rid: int, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    r = db.get(CommunityReport, rid)
    if not r:
        raise HTTPException(404, "Not found")
    if r.status != "pending":
        raise HTTPException(409, f"Report already {r.status}")
    ind = indicator_for(r)
    if ind and r.kind == "url" and is_allowlisted(ind):
        raise HTTPException(400, f"'{ind}' is a verified allowlisted domain and cannot be blacklisted.")
    r.status = "approved"
    if ind and not db.query(ThreatBlacklist).filter(ThreatBlacklist.indicator == ind).first():
        db.add(ThreatBlacklist(indicator=ind, kind=r.kind, category=r.category, source_report_id=r.id))
    db.commit()
    return {**out(r), "blacklisted_indicator": ind}


@router.post("/reports/{rid}/reject")
def reject(rid: int, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    r = db.get(CommunityReport, rid)
    if not r:
        raise HTTPException(404, "Not found")
    if r.status != "pending":
        raise HTTPException(409, f"Report already {r.status}")
    r.status = "rejected"; db.commit()
    return out(r)


@router.get("/blacklist")
def blacklist(db: Session = Depends(get_db), _: User = Depends(admin_user)):
    return [{"id": b.id, "indicator": b.indicator, "kind": b.kind, "category": b.category, "created_at": b.created_at.isoformat()}
            for b in db.query(ThreatBlacklist).order_by(ThreatBlacklist.id.desc()).limit(200)]
