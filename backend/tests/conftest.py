import os, sys, tempfile
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ.update({"DATABASE_URL": f"sqlite:///{_tmp.name}", "ENABLE_NETWORK_CHECKS": "false", "JWT_SECRET": "test-secret",
                   "ADMIN_USERNAME": "admin", "ADMIN_PASSWORD": "adminpass123", "RATE_LIMIT_PER_MIN": "100000",
                   "SCAN_RATE_LIMIT_PER_MIN": "100000", "AUTH_RATE_LIMIT_PER_MIN": "100000"})
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def _auth(client, user, pw="password123", register=True):
    if register:
        client.post("/auth/register", json={"username": user, "password": pw})
    r = client.post("/auth/login", json={"username": user, "password": pw})
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="session")
def user_h(client):
    return _auth(client, "alice")


@pytest.fixture(scope="session")
def admin_h(client):
    return _auth(client, "admin", "adminpass123", register=False)
