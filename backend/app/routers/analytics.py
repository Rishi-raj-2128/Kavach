from collections import Counter
from datetime import timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import ScanLog, CommunityReport, ThreatBlacklist, now

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    """Aggregate, non-identifying platform statistics."""
    total = db.query(func.count(ScanLog.id)).scalar() or 0
    verdicts = dict(db.query(ScanLog.verdict, func.count()).group_by(ScanLog.verdict).all())
    kinds = dict(db.query(ScanLog.kind, func.count()).group_by(ScanLog.kind).all())
    cat_counter = Counter()
    for (c,) in db.query(ScanLog.categories).filter(ScanLog.categories != "").limit(5000):
        cat_counter.update(c.split(","))
    since = now() - timedelta(days=7)
    daily = Counter(d.created_at.strftime("%a %d") for d in db.query(ScanLog.created_at).filter(ScanLog.created_at >= since).all() for d in [d])
    return {
        "total_scans": total,
        "verdicts": [{"name": v, "value": verdicts.get(v, 0)} for v in ("Safe", "Suspicious", "High Risk")],
        "by_kind": [{"name": k, "value": v} for k, v in kinds.items()],
        "top_categories": [{"name": k, "value": v} for k, v in cat_counter.most_common(8) if k not in ("blacklisted",)],
        "last_7_days": [{"name": k, "value": v} for k, v in daily.items()],
        "blacklist_size": db.query(func.count(ThreatBlacklist.id)).scalar() or 0,
        "approved_reports": db.query(func.count(CommunityReport.id)).filter(CommunityReport.status == "approved").scalar() or 0,
    }
