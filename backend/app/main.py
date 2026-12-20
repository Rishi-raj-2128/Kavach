import logging
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
from . import config
from .db import Base, engine, SessionLocal
from .models import User
from .ratelimit import general_limiter
from .routers import auth, scan, reports, admin, analytics
from .security import hash_password

log = logging.getLogger("scamshield")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    if config.JWT_SECRET == "dev-only-insecure-secret":
        log.warning("JWT_SECRET is the insecure default — set it in production!")
    if config.ADMIN_USERNAME and config.ADMIN_PASSWORD:
        with SessionLocal() as db:
            if not db.query(User).filter(User.username == config.ADMIN_USERNAME.lower()).first():
                db.add(User(username=config.ADMIN_USERNAME.lower(), password_hash=hash_password(config.ADMIN_PASSWORD), role="admin"))
                db.commit()
    yield


app = FastAPI(title="ScamShield API", version="1.0.0", lifespan=lifespan, dependencies=[Depends(general_limiter)])
async def catch_errors(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as exc:  # sits *inside* CORS, so the 500 still gets CORS headers
        log.exception("Unhandled error on %s", request.url.path)
        return JSONResponse({"detail": f"Server error ({type(exc).__name__}). Check the backend terminal for details."}, status_code=500)


app.add_middleware(BaseHTTPMiddleware, dispatch=catch_errors)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                         "Cache-Control": "no-store"})
    return resp


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error")
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


for r in (auth.router, scan.router, reports.router, admin.router, analytics.router):
    app.include_router(r)


@app.get("/health")
def health():
    return {"status": "ok"}
