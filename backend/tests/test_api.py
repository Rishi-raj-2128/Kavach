import asyncio
import pytest
from app import netcheck, ratelimit, config


def test_health_and_routes(client):
    assert client.get("/health").json() == {"status": "ok"}
    paths = set(client.get("/openapi.json").json()["paths"])
    for p in ("/scan/url", "/scan/sms", "/scan/qr", "/reports", "/admin/reports", "/analytics/summary"):
        assert p in paths


def test_register_login_and_role_not_client_controlled(client):
    r = client.post("/auth/register", json={"username": "bob_1", "password": "password123", "role": "admin"})
    assert r.status_code == 201 and r.json()["user"]["role"] == "user"
    assert client.post("/auth/register", json={"username": "bob_1", "password": "password123"}).status_code == 409
    assert client.post("/auth/login", json={"username": "bob_1", "password": "wrongpass1"}).status_code == 401
    assert client.post("/auth/register", json={"username": "x", "password": "short"}).status_code == 422


def test_auth_required_endpoints(client, user_h):
    assert client.get("/scan/history").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    assert client.get("/auth/me", headers=user_h).json()["username"] == "alice"


@pytest.mark.parametrize("path,body", [
    ("/scan/url", {"url": "a"}), ("/scan/url", {"url": "http://x.com/a b"}), ("/scan/url", {"url": "x" * 3000}),
    ("/scan/sms", {"text": ""}), ("/scan/sms", {"text": "y" * 6000}), ("/scan/qr", {"payload": ""}), ("/scan/url", {}),
])
def test_input_validation(client, path, body):
    assert client.post(path, json=body).status_code == 422


def test_scan_endpoints_shape_and_history(client, user_h):
    r = client.post("/scan/url", json={"url": "http://paypa1-secure-login.xyz/verify"}, headers=user_h).json()
    assert r["verdict"] == "High Risk" and 0 <= r["score"] <= 100 and r["flags"] and r["advice"]
    assert all({"title", "explanation", "points"} <= f.keys() for f in r["flags"])
    s = client.post("/scan/sms", json={"text": "Dear customer your SBI KYC expired. Update now http://sbi-kyc.xyz/u"}, headers=user_h).json()
    assert s["verdict"] in ("Suspicious", "High Risk") and s["highlights"]
    q = client.post("/scan/qr", json={"payload": "upi://collect?pa=refund99@ybl&pn=SBI%20Refund&am=4999&tn=refund"}, headers=user_h).json()
    assert q["kind"] == "qr" and q["verdict"] == "High Risk" and q["details"]["qr_type"] == "upi"
    h = client.get("/scan/history", headers=user_h).json()
    assert len(h) >= 3 and {"url", "sms", "qr"} <= {x["kind"] for x in h}


def test_allowlist_prevents_false_positive(client):
    r = client.post("/scan/url", json={"url": "https://accounts.google.com/signin/verify?account=1"}).json()
    assert r["verdict"] == "Safe" and r["details"].get("allowlisted")


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "10.0.0.5", "192.168.1.1", "169.254.169.254", "0.0.0.0", "::1", "172.16.0.1"])
def test_ssrf_guard_blocks_private_hosts(host):
    assert netcheck.host_is_public(host) is False


def test_ssrf_redirect_blocks_localhost():
    r = asyncio.run(netcheck.inspect_redirects("http://127.0.0.1:8000/admin"))
    assert r["blocked"] is True and len(r["chain"]) == 1


def test_redirect_hop_limit_and_private_hop(monkeypatch):
    import httpx
    monkeypatch.setattr(netcheck, "host_is_public", lambda h: h != "internal.local")
    calls = []

    def handler(request):
        calls.append(str(request.url))
        assert request.method == "HEAD"
        nxt = {"a.example": "http://b.example/", "b.example": "http://internal.local/secret"}.get(request.url.host)
        return httpx.Response(302, headers={"location": nxt}) if nxt else httpx.Response(200)

    real = httpx.AsyncClient
    monkeypatch.setattr(netcheck.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    r = asyncio.run(netcheck.inspect_redirects("http://a.example/"))
    assert r["blocked"] and r["chain"][-1] == "http://internal.local/secret" and len(calls) == 2


def test_community_flow_and_blacklist(client, user_h, admin_h):
    assert client.post("/reports", json={"kind": "url", "content": "http://evil-bank-login.xyz/x", "category": "phishing_url"}).status_code == 401
    rep = client.post("/reports", json={"kind": "url", "content": "http://evil-bank-login.xyz/x", "category": "phishing_url", "description": "got it by SMS"}, headers=user_h).json()
    assert rep["status"] == "pending"
    assert all(r["id"] != rep["id"] for r in client.get("/reports").json())  # not public until approved
    assert client.get("/admin/reports", headers=user_h).status_code == 403
    assert client.post(f"/admin/reports/{rep['id']}/approve", headers=user_h).status_code == 403
    ok = client.post(f"/admin/reports/{rep['id']}/approve", headers=admin_h).json()
    assert ok["status"] == "approved" and ok["blacklisted_indicator"] == "evil-bank-login.xyz"
    assert client.post(f"/admin/reports/{rep['id']}/approve", headers=admin_h).status_code == 409
    scan = client.post("/scan/url", json={"url": "https://evil-bank-login.xyz/anything"}).json()
    assert scan["score"] == 100 and "blacklisted" in scan["categories"]
    assert client.post(f"/reports/{rep['id']}/upvote", headers=user_h).json()["upvotes"] == 1
    assert client.post(f"/reports/{rep['id']}/upvote", headers=user_h).status_code == 409


def test_cannot_blacklist_allowlisted_domain(client, user_h, admin_h):
    rep = client.post("/reports", json={"kind": "url", "content": "https://www.google.com/", "category": "other"}, headers=user_h).json()
    r = client.post(f"/admin/reports/{rep['id']}/approve", headers=admin_h)
    assert r.status_code == 400 and "allowlisted" in r.json()["detail"]
    assert client.post(f"/admin/reports/{rep['id']}/reject", headers=admin_h).json()["status"] == "rejected"


def test_upi_blacklist(client, user_h, admin_h):
    rep = client.post("/reports", json={"kind": "upi", "content": "scammer77@okaxis", "category": "upi_fraud"}, headers=user_h).json()
    client.post(f"/admin/reports/{rep['id']}/approve", headers=admin_h)
    r = client.post("/scan/qr", json={"payload": "upi://pay?pa=scammer77@okaxis&pn=Shop&am=10"}).json()
    assert r["score"] == 100


def test_analytics(client):
    d = client.get("/analytics/summary").json()
    assert d["total_scans"] > 0 and len(d["verdicts"]) == 3


def test_rate_limiting(client):
    old = config.SCAN_RATE_LIMIT
    config.SCAN_RATE_LIMIT = 3
    ratelimit.scan_limiter.reset()
    codes = [client.post("/scan/sms", json={"text": "hello there friend"}).status_code for _ in range(5)]
    config.SCAN_RATE_LIMIT = old
    ratelimit.scan_limiter.reset()
    assert codes[:3] == [200] * 3 and codes[3:] == [429, 429]
