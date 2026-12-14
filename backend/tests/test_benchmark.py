"""Benchmark: 25 safe + 25 scam cases through the real API. Run `pytest -s tests/test_benchmark.py` for the report."""
import pytest
from app import mlmodels
from .benchmark_cases import SAFE, SCAM

ENDPOINT = {"url": ("/scan/url", "url"), "sms": ("/scan/sms", "text"), "qr": ("/scan/qr", "payload")}


def run(client):
    out = []
    for label, cases in (("safe", SAFE), ("scam", SCAM)):
        for kind, text in cases:
            path, key = ENDPOINT[kind]
            r = client.post(path, json={key: text}).json()
            predicted_scam = r["verdict"] != "Safe"
            out.append((label, kind, text, r["score"], r["verdict"], predicted_scam == (label == "scam")))
    return out


def report(rows, title):
    tp = sum(1 for l, *_, ok in rows if l == "scam" and ok); fn = sum(1 for l, *_, ok in rows if l == "scam" and not ok)
    tn = sum(1 for l, *_, ok in rows if l == "safe" and ok); fp = sum(1 for l, *_, ok in rows if l == "safe" and not ok)
    acc = (tp + tn) / len(rows)
    print(f"\n== {title}: accuracy {acc:.0%} | scam recall {tp}/{tp + fn} | false positives {fp}/{tn + fp}")
    for l, k, t, s, v, ok in rows:
        if not ok:
            print(f"   MISS [{l}/{k}] score={s} verdict={v}: {t[:90]}")
    return acc, fp, fn


def test_benchmark_hybrid(client):
    rows = run(client)
    assert len(rows) == 50
    acc, fp, fn = report(rows, "HYBRID (rules + ML)")
    assert acc >= 0.92 and fp <= 1 and fn <= 3


def test_benchmark_rules_only(client, monkeypatch):
    monkeypatch.setattr(mlmodels, "url_probability", lambda u: None)
    monkeypatch.setattr(mlmodels, "sms_probability", lambda t: (None, []))
    acc, fp, fn = report(run(client), "RULES ONLY (ML disabled)")
    assert acc >= 0.88
