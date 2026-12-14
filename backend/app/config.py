import os
from pathlib import Path


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes")


_db = os.getenv("DATABASE_URL", "sqlite:///./scamshield.db")
if _db.startswith("postgres://"):
    _db = _db.replace("postgres://", "postgresql://", 1)
DATABASE_URL = _db

JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-insecure-secret")
JWT_ALG = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ENABLE_NETWORK_CHECKS = _bool("ENABLE_NETWORK_CHECKS", True)
RDAP_TIMEOUT = float(os.getenv("RDAP_TIMEOUT_SECONDS", "2"))
RATE_LIMIT = int(os.getenv("RATE_LIMIT_PER_MIN", "60"))
SCAN_RATE_LIMIT = int(os.getenv("SCAN_RATE_LIMIT_PER_MIN", "20"))
AUTH_RATE_LIMIT = int(os.getenv("AUTH_RATE_LIMIT_PER_MIN", "10"))
TRUST_PROXY = _bool("TRUST_PROXY", False)
MODEL_DIR = Path(os.getenv("MODEL_DIR", Path(__file__).resolve().parents[2] / "ml" / "models"))
MAX_URL_LEN = 2048
MAX_TEXT_LEN = 5000
