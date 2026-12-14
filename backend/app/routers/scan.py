from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .. import scanner
from ..db import get_db
from ..models import ScanLog, User
from ..ratelimit import scan_limiter
from ..schemas import UrlIn, TextIn, QrIn
from ..security import optional_user, current_user

router = APIRouter(prefix="/scan", tags=["scan"])


def _log(db: Session, user: User | None, kind: str, preview: str, r: dict):
    db.add(ScanLog(user_id=user.id if user else None, kind=kind, input_preview=preview[:300], score=r["score"],
                   verdict=r["verdict"], categories=",".join(r["categories"])[:300]))
    db.commit()


@router.post("/url", dependencies=[Depends(scan_limiter)])
async def scan_url(body: UrlIn, db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    r = await scanner.scan_url(body.url, db)
    _log(db, user, "url", body.url, r)
    return r


@router.post("/sms", dependencies=[Depends(scan_limiter)])
async def scan_sms(body: TextIn, db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    r = await scanner.scan_sms(body.text, db)
    _log(db, user, "sms", body.text, r)
    return r


@router.post("/qr", dependencies=[Depends(scan_limiter)])
async def scan_qr(body: QrIn, db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    r = await scanner.scan_qr(body.payload, db)
    _log(db, user, "qr", body.payload, r)
    return r


@router.get("/history")
def history(db: Session = Depends(get_db), user: User = Depends(current_user), limit: int = 50):
    rows = db.query(ScanLog).filter(ScanLog.user_id == user.id).order_by(ScanLog.id.desc()).limit(min(limit, 200)).all()
    return [{"id": r.id, "kind": r.kind, "input": r.input_preview, "score": r.score, "verdict": r.verdict,
             "categories": [c for c in r.categories.split(",") if c], "created_at": r.created_at.isoformat()} for r in rows]
