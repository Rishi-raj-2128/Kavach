import asyncio
import os
import pytest
from app import config, mlmodels
from app.features import levenshtein, url_features, typosquat, FEATURE_NAMES
from app.scanner import scan_sms, scan_url, scan_upi, extract_urls
from app.db import SessionLocal


@pytest.fixture()
def db(client):
    with SessionLocal() as s:
        yield s


def test_levenshtein():
    assert levenshtein("paypal", "paypall") == 1 and levenshtein("", "abc") == 3 and levenshtein("abc", "abc") == 0


def test_feature_count_at_least_15():
    f = url_features("http://sub.a.b.example.xyz:8080/a//b?x=1&y=2")
    assert len(FEATURE_NAMES) >= 15 and set(f) == set(FEATURE_NAMES)
    assert f["risky_tld"] and f["has_port"] and f["double_slash_path"] and not f["is_https"] and f["num_params"] == 2


@pytest.mark.parametrize("host,brand", [("g00gle.com", "google"), ("paypall.com", "paypal"), ("amaz0n-offers.in", "amazon"), ("netfIix.com", "netflix")])
def test_typosquat_detected(host, brand):
    assert typosquat(host)[0] == brand


@pytest.mark.parametrize("host", ["google.com", "example-bakery.com", "github.com", "greenleaf.in"])
def test_no_typosquat_false_positive(host):
    assert typosquat(host)[0] is None


def test_models_exist_small_and_load():
    for n in ("url_model", "sms_model"):
        f = config.MODEL_DIR / f"{n}.joblib"
        assert f.exists() and f.stat().st_size < 30 * 1024 * 1024
    assert mlmodels.url_probability("http://paypa1-secure-login.xyz/verify") > 0.8
    assert mlmodels.url_probability("https://www.wikipedia.org/wiki/Python") < 0.3
    p, terms = mlmodels.sms_probability("Your KYC has expired, update immediately or account will be blocked")
    assert p > 0.7 and terms


def test_sms_highlights_point_at_exact_text(db):
    t = "Dear customer your SBI KYC is expired. Update immediately http://sbi-kyc.xyz/u"
    r = asyncio.run(scan_sms(t, db))
    assert r["highlights"] and all(t[h["start"]:h["end"]] == h["text"] for h in r["highlights"])
    assert "kyc_scam" in r["categories"]


def test_negated_otp_warning_is_not_flagged(db):
    r = asyncio.run(scan_sms("Your OTP is 123456. Do not share this OTP with anyone.", db))
    assert r["verdict"] == "Safe" and not any(f["code"] == "otp_share" for f in r["flags"])
    r2 = asyncio.run(scan_sms("Please share the OTP you received to get your refund", db))
    assert any(f["code"] == "otp_share" for f in r2["flags"])


def test_upi_parsing(db):
    r = scan_upi("upi://pay?pa=shop@okicici&pn=Shop%20Name&am=250&tn=lunch&cu=INR", db)
    d = r["details"]
    assert (d["payee_vpa"], d["payee_name"], d["amount"], d["note"]) == ("shop@okicici", "Shop Name", "250", "lunch") and r["verdict"] == "Safe"
    assert scan_upi("upi://collect?pa=x@ybl&pn=SBI&am=10", db)["verdict"] != "Safe"
    assert any(f["code"] == "bad_vpa" for f in scan_upi("upi://pay?pa=not-a-vpa&pn=A", db)["flags"])


def test_extract_urls():
    u = extract_urls("pay at http://a.xyz/x, or bit.ly/abc123. also www.evil.top/y!")
    assert "http://a.xyz/x" in u and "bit.ly/abc123" in u and "www.evil.top/y" in u


def test_explanations_present_for_every_flag(db):
    r = asyncio.run(scan_url("http://secure-sbi-kyc.xyz/update?id=1", db))
    assert r["flags"] and all(f["explanation"] and f["title"] for f in r["flags"])


def test_org_impersonation_in_path_is_flagged(db):
    r = asyncio.run(scan_url("https://www.bholananda.org/national_institute_of_open_schooling_nios", db))
    assert r["verdict"] != "Safe"
    f = next(f for f in r["flags"] if f["code"] == "brand_misuse")
    assert "nios.ac.in" in f["explanation"]
    assert asyncio.run(scan_url("http://nios-ac.in", db))["verdict"] != "Safe"
    assert asyncio.run(scan_url("https://www.nios.ac.in/admission", db))["details"]["allowlisted"]


def test_short_brand_names_need_whole_word_match(db):
    for u in ["https://www.thehindu.com/news/international/taxis-in-delhi", "https://greenleafbakery.in/menu/cakes"]:
        assert not any(f["code"] == "brand_misuse" for f in asyncio.run(scan_url(u, db))["flags"]), u


def test_unverified_flag_exposed(db):
    r = asyncio.run(scan_url("https://quiet-garden-blog.com/about", db))
    assert r["verdict"] == "Safe" and r["details"]["allowlisted"] is False and r["details"]["host"]


def test_fake_government_domains(db):
    bad = asyncio.run(scan_url("http://centralexcisegov.in/aboutus.php", db))
    assert bad["verdict"] == "High Risk" and any(f["code"] == "gov_impersonation" for f in bad["flags"])
    assert asyncio.run(scan_url("https://gov.in.refund-portal.xyz/login", db))["verdict"] != "Safe"
    for ok in ["https://www.cbic.gov.in/", "https://incometax.gov.in/iec/foportal/", "https://www.nic.in/"]:
        assert asyncio.run(scan_url(ok, db))["details"]["allowlisted"], ok
    for fine in ["https://govind-sweets.in/about", "https://www.cleartax.in/s/gst-registration"]:
        r = asyncio.run(scan_url(fine, db))
        assert not any(f["code"] in ("gov_impersonation", "agency_name") for f in r["flags"]), fine


def test_ml_learned_fake_gov_pattern():
    assert mlmodels.url_probability("http://centralexcisegov.in/aboutus.php") > 0.8
    assert mlmodels.url_probability("http://passport-gov.in/login.php") > 0.7          # unseen name, same pattern
    assert mlmodels.url_probability("https://www.cbic.gov.in/about.php") < 0.3        # real gov site stays benign
