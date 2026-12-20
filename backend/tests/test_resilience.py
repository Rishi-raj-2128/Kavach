from app import mlmodels, main


def test_broken_models_fall_back_to_rules(client, monkeypatch):
    class Boom:
        def predict_proba(self, *_): raise ValueError("version mismatch")
    monkeypatch.setattr(mlmodels, "_load", lambda: {"url_model": Boom(), "sms_model": {"vectorizer": None, "classifier": None}})
    r = client.post("/scan/url", json={"url": "http://nios-ac.in"})
    assert r.status_code == 200 and r.json()["details"]["ml_probability"] is None
    assert client.post("/scan/sms", json={"text": "hello friend, lunch at 1?"}).status_code == 200


def test_server_errors_keep_cors_headers(client, monkeypatch):
    async def boom(*a, **k): raise RuntimeError("kaboom")
    monkeypatch.setattr("app.routers.scan.scanner.scan_url", boom)
    r = client.post("/scan/url", json={"url": "http://x.com"}, headers={"Origin": "http://localhost:5173"})
    assert r.status_code == 500 and "RuntimeError" in r.json()["detail"]
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"
