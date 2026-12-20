"""Hybrid (rules + ML) scoring engines for URLs, SMS/WhatsApp text, UPI strings and QR payloads."""
import asyncio
import re
from urllib.parse import urlparse, parse_qs, unquote
from sqlalchemy.orm import Session
from . import config, mlmodels, netcheck
from .allowlist import is_allowlisted, registered_domain, BRANDS, OFFICIAL
from .features import url_features, typosquat, find_brand, parse, is_ip, SHORTENERS, RISKY_TLDS, KEYWORDS
from .models import ThreatBlacklist

ADVICE = {
    "Safe": "No strong scam signals found. Still avoid sharing OTPs, PINs or passwords.",
    "Suspicious": "Treat with caution. Do not click links, share OTPs, or pay anything until you verify via the official app or website.",
    "High Risk": "Do NOT click, reply, pay, or share any codes. Block the sender and report it (India: cybercrime.gov.in / 1930).",
}


async def _budget(coro, seconds, default=None):
    """Run a network check under a hard deadline; on timeout/failure return `default` (scan continues without it)."""
    try:
        return await asyncio.wait_for(coro, seconds)
    except (asyncio.TimeoutError, OSError):
        return default


def verdict_for(score: int) -> str:
    return "Safe" if score < 30 else "Suspicious" if score < 60 else "High Risk"


def flag(code, title, points, explanation, category):
    return {"code": code, "title": title, "points": points, "explanation": explanation, "category": category}


def span(text, needle, reason):
    i = text.lower().find(needle.lower())
    return [{"start": i, "end": i + len(needle), "text": text[i:i + len(needle)], "reason": reason}] if i >= 0 else []


def finalize(kind, score, flags, highlights, categories, details=None):
    score = max(0, min(100, int(round(score))))
    v = verdict_for(score)
    return {
        "kind": kind, "score": score, "verdict": v, "flags": sorted(flags, key=lambda f: -f["points"]),
        "highlights": sorted(highlights, key=lambda h: h["start"]), "categories": sorted(set(categories)),
        "details": details or {}, "advice": ADVICE[v],
    }


def ml_points(p):
    """ML is a supporting signal: contributes nothing below 30% confidence, up to 35 points at 100%."""
    return 0 if p is None else 35 * max(0.0, (p - 0.3) / 0.7)


def blacklisted(db: Session, indicator: str):
    return db.query(ThreatBlacklist).filter(ThreatBlacklist.indicator == indicator.lower()).first()


# ---------------------------------------------------------------- URL
async def scan_url(raw: str, db: Session, deep: bool = True) -> dict:
    url, p, host = parse(raw)
    flags, hl, cats, details = [], [], [], {}
    if not host or p.scheme not in ("http", "https"):
        return finalize("url", 50, [flag("invalid", "Unsupported or malformed URL", 50, "Only http/https links can be analysed.", "phishing_url")], [], [], {})
    reg = registered_domain(host)
    details.update({"host": host, "registered_domain": reg})

    bl = blacklisted(db, reg) or blacklisted(db, host)
    if bl:
        f = flag("blacklisted", "Known malicious (community verified)", 100, f"This domain was reported by the community and verified by moderators as '{bl.category}'.", bl.category)
        return finalize("url", 100, [f], span(raw, host, "blacklisted domain"), [bl.category, "blacklisted"], details)

    feats = url_features(raw)
    details["features"] = feats
    ml = mlmodels.url_probability(raw)
    details["ml_probability"] = None if ml is None else round(ml, 3)
    details["allowlisted"] = False

    if is_allowlisted(host) and not feats["has_at_symbol"]:
        details["allowlisted"] = True
        return finalize("url", min(5, round((ml or 0) * 10)), [], [], [], details)

    brand, dist = typosquat(host)
    if brand is not None:
        flags.append(flag("typosquat", f"Look-alike of '{brand}'", 35, f"The domain '{reg}' imitates the brand '{brand}' (edit distance {dist}, with look-alike characters normalised). Attackers register near-identical names to fool you.", "typosquatting"))
        hl += span(raw, reg.split(".")[0], "brand look-alike"); cats.append("typosquatting")
    elif feats["brand_misuse"]:
        mb = find_brand(host, p.path) or ""
        off = OFFICIAL.get(mb)
        flags.append(flag("brand_misuse", f"Mentions '{mb}' but isn't its official site", 30, f"This link names '{mb}', but the domain '{reg}' is not {mb}'s verified website" + (f" (the official site is {off})." if off else ".") + " Impersonation pages often hide a trusted name inside an unrelated domain.", "impersonation"))
        hl += span(raw, mb, "organisation name on an unrelated domain"); cats.append("impersonation")
    if feats["gov_impersonation"]:
        flags.append(flag("gov_impersonation", "Imitates an Indian government website", 40,
                          f"Genuine government portals end in .gov.in or .nic.in. '{reg}' only borrows government wording inside an ordinary commercial address — a classic fraud pattern used for fake excise, tax, customs, passport and scheme sites.", "impersonation"))
        hl += span(raw, reg.split(".")[0], "government-style name on a non-government domain"); cats.append("impersonation")
    elif feats["agency_hits"]:
        flags.append(flag("agency_name", "Government agency name on a non-government domain", 15,
                          "The address contains the name of a government department but is not a .gov.in / .nic.in site.", "impersonation")); cats.append("impersonation")
    if feats["has_ip_host"]:
        flags.append(flag("ip_host", "Raw IP address as host", 25, "Legitimate services almost never use a bare IP address in links.", "phishing_url")); hl += span(raw, host, "IP host"); cats.append("phishing_url")
    tld = host.rsplit(".", 1)[-1]
    if feats["risky_tld"]:
        flags.append(flag("risky_tld", f"Risky TLD '.{tld}'", 12, "This top-level domain is cheap and heavily abused for throw-away scam sites.", "phishing_url")); hl += span(raw, "." + tld, "risky TLD")
    if not feats["is_https"]:
        flags.append(flag("no_https", "Not using HTTPS", 8, "The connection is unencrypted. (HTTPS alone does not prove a site is safe.)", "phishing_url"))
    if feats["is_shortener"]:
        flags.append(flag("shortener", "URL shortener hides the real destination", 8, "Shortened links conceal where you will land.", "phishing_url")); hl += span(raw, reg, "shortener")
    if feats["has_at_symbol"]:
        flags.append(flag("at_symbol", "'@' trick in URL", 20, "Everything before '@' is ignored by browsers; it is used to disguise the real host.", "phishing_url"))
    if feats["has_punycode"]:
        flags.append(flag("punycode", "Punycode / homograph domain", 20, "The domain uses internationalised characters that can look identical to Latin letters.", "typosquatting"))
    if feats["subdomain_depth"] >= 3:
        flags.append(flag("deep_subdomain", "Excessive subdomains", 10, f"{feats['subdomain_depth']} subdomain levels are used to bury the real domain.", "phishing_url"))
    if feats["num_hyphens_host"] >= 3:
        flags.append(flag("hyphens", "Many hyphens in domain", 8, "Long hyphenated names (e.g. secure-bank-login-verify) are typical of phishing domains.", "phishing_url"))
    kws = [k for k in KEYWORDS if k in raw.lower()]
    if len(kws) >= 2:
        flags.append(flag("keywords", "Credential/urgency keywords", 10 if len(kws) < 3 else 15, f"Link contains sensitive words: {', '.join(kws[:5])}.", "phishing_url"))
        for k in kws[:4]:
            hl += span(raw, k, "sensitive keyword")
    if feats["has_port"]:
        flags.append(flag("port", "Non-standard port", 8, "Unusual port in the link.", "phishing_url"))
    if feats["url_length"] > 100:
        flags.append(flag("long_url", "Very long URL", 5, "Long URLs are used to hide the suspicious part from view.", "phishing_url"))

    if deep and not feats["has_ip_host"]:
        age = await _budget(netcheck.domain_age_days(reg, db), 3.0)
        details["domain_age_days"] = None if age is None else round(age)
        if age is None:
            details["domain_age_note"] = "Domain age unavailable (lookup timed out or unsupported TLD) — skipped."
        elif age < 30:
            flags.append(flag("new_domain", f"Domain registered {round(age)} days ago", 30, "Brand-new domains are a hallmark of zero-day phishing campaigns.", "phishing_url"))
        elif age < 180:
            flags.append(flag("young_domain", f"Domain only {round(age)} days old", 12, "Young domains deserve extra caution.", "phishing_url"))
    if deep and config.ENABLE_NETWORK_CHECKS:
        r = await _budget(netcheck.inspect_redirects(url), 4.0, {"chain": [url], "blocked": False, "error": "timeout"})
        details["redirect_chain"] = r["chain"]
        if r["blocked"] and len(r["chain"]) > 1:
            flags.append(flag("internal_redirect", "Redirects to a private/internal address", 40, "A redirect hop points at a local/private network address (blocked by our SSRF guard).", "malicious_redirect")); cats.append("malicious_redirect")
        elif len(r["chain"]) > 1:
            final = urlparse(r["chain"][-1]).hostname or ""
            if registered_domain(final) != reg and not is_allowlisted(final):
                flags.append(flag("redirect", "Redirects to a different, unverified domain", 10, f"Link ends up at '{final}'.", "malicious_redirect")); cats.append("malicious_redirect")
                fb = blacklisted(db, registered_domain(final))
                if fb:
                    flags.append(flag("redirect_blacklisted", "Redirect target is blacklisted", 60, "The final destination is a verified threat.", fb.category))
            if len(r["chain"]) >= 3:
                flags.append(flag("multi_redirect", f"{len(r['chain']) - 1} redirect hops", 5, "Chained redirects obscure the final page.", "malicious_redirect"))

    score = ml_points(ml) + sum(f["points"] for f in flags)
    if ml is not None and ml > 0.7:
        flags.append(flag("ml_url", "ML model: URL pattern matches phishing", round(ml * 15), f"The lexical-pattern classifier rates this URL {round(ml * 100)}% phishing-like.", "phishing_url"))
    if score >= 30 and not cats:
        cats.append("phishing_url")
    return finalize("url", score, flags, hl, cats, details)


# ---------------------------------------------------------------- SMS
NEG = re.compile(r"(do not|don't|dont|never|not|won't|shouldn't|should not)\W+(?:\w+\W+){0,4}$", re.I)
F = re.I | re.S
SMS_RULES = [
    ("kyc", "kyc_scam", 30, "Fake KYC / account-block threat", "Scammers claim your KYC/PAN is expiring or your account will be blocked to make you click a link.",
     r"(?:\b(?:kyc|pan|aadhaar|aadhar)\b.{0,60}\b(?:update|expire[sd]?|suspend(?:ed)?|block(?:ed)?|verify|verification|pending|incomplete)\b|\baccount\b.{0,40}\b(?:will be|has been|is)\b.{0,15}\b(?:blocked|suspended|frozen|deactivated|closed)\b)", False),
    ("urgency", "urgency", 12, "Artificial urgency", "Pressure phrases push you to act before thinking.",
     r"\b(?:immediately|urgent(?:ly)?|within \d+\s*(?:hours?|hrs?|minutes?|mins?)|today only|last chance|final notice|expires? (?:today|soon|tonight)|act now|right away)\b", False),
    ("courier", "courier_scam", 30, "Courier / customs fee scam", "Fake delivery or customs messages ask for a small 'fee' to steal card or UPI details.",
     r"\b(?:customs|parcel|package|courier|shipment|delivery)\b.{0,80}\b(?:fee|charges?|duty|pay(?:ment)?|held|on hold|unable to deliver|incomplete address|reschedule)\b", False),
    ("electricity", "electricity_scam", 30, "Electricity disconnection threat", "Fraudsters threaten power cuts for 'unpaid bills' to make you call or install an app.",
     r"\b(?:electricity|power|bijli|electric(?:ity)? bill)\b.{0,80}\b(?:disconnect(?:ed|ion)?|cut|unpaid|overdue|tonight|last date)\b", False),
    ("otp_share", "otp_refund_trap", 30, "Asks you to share OTP / PIN", "Banks never ask for OTPs, UPI PINs, CVV or passwords.",
     r"\b(?:share|send|tell|forward|give|provide|reply with|enter|submit|confirm)\b.{0,30}\b(?:otp|upi pin|mpin|cvv|pin|password|card number)\b", True),
    ("refund", "otp_refund_trap", 30, "Refund / cashback lure", "'Refund' or 'cashback' links lead to fake payment pages; real refunds never need you to pay or scan.",
     r"\b(?:refund|cashback|reversal|reward points?)\b.{0,70}\b(?:click|link|http|verify|upi|otp|scan|claim|redeem|expire)\b", False),
    ("scan_receive", "upi_fraud", 35, "'Scan to receive money' trick", "Scanning a QR or approving a request only ever SENDS money — you cannot receive money that way.",
     r"\b(?:scan|qr|approve|accept)\b.{0,50}\b(?:receive|get|credit|collect request)\b.{0,25}\b(?:money|payment|refund|amount|rs\.?|₹)", False),
    ("impersonation", "impersonation", 30, "Impersonation of a relative or boss", "'New number' messages and urgent money/gift-card requests from 'your boss or child' are classic social engineering.",
     r"(?:\b(?:mom|mum|dad|bro|beta|papa|mummy)\b.{0,50}\b(?:new number|lost my phone|phone (?:is )?(?:broken|dead|stolen))\b|\b(?:this is|i am|i'm)\b.{0,15}\b(?:your )?(?:ceo|boss|manager|director|md)\b.{0,100}\b(?:gift cards?|transfer|urgent|wire)\b|\bsave (?:this|my) (?:new )?number\b)", False),
    ("prize", "prize_lottery", 30, "Prize / lottery claim", "You cannot win a contest you never entered. These lure you into paying 'processing fees'.",
     r"(?:\byou(?:'ve| have) won\b|\bcongratulations\b.{0,50}\b(?:won|selected|winner|lucky)\b|\blottery\b|\blucky draw\b|\bclaim your (?:prize|reward|gift)\b)", False),
    ("job_invest", "job_investment", 30, "Fake job / investment scheme", "Easy-money 'tasks', guaranteed returns and work-from-home income offers are a leading WhatsApp scam.",
     r"(?:\bpart[- ]?time (?:job|work)\b|\bwork from home\b.{0,60}\b(?:earn|income|salary|daily)\b|\bearn\s*(?:rs\.?|₹|inr)?\s?\d[\d,]*\s*(?:per|/|a)\s*(?:day|hour|week)\b|\bdaily (?:income|earnings?|payout)\b|\bguaranteed (?:returns?|profit)\b|\bdouble your (?:money|investment)\b|\b(?:like|subscribe|rate)\b.{0,40}\b(?:earn|commission)\b|\btask.{0,30}\bcommission\b)", False),
    ("authority", "authority_threat", 30, "Threat from fake authority", "Scammers pose as police, tax, telecom or customs officers and threaten arrest or SIM blocking.",
     r"\b(?:income tax|cbi|police|trai|customs|narcotics|rbi|cyber ?crime)\b.{0,100}\b(?:arrest|legal action|warrant|blocked|case|fir|penalty|illegal)\b|\b(?:sim|number|aadhaar)\b.{0,30}\b(?:will be|has been)\b.{0,15}\b(?:blocked|deactivated|suspended|disconnected)\b", False),
    ("generic_greeting", "phishing_url", 8, "Generic greeting", "Real banks address you by name; 'Dear customer' is a mass-phishing tell.",
     r"\bdear (?:customer|user|account holder|valued customer|sir/?madam|member)\b", False),
    ("callback", "authority_threat", 8, "Callback number in a threat message", "Pushing you to call a number lets scammers pressure you live.",
     r"\b(?:call|contact|whatsapp|dial)\b.{0,25}\+?\d[\d\s\-]{8,}\d", False),
]
URL_RE = re.compile(
    r"(?:https?://|www\.)[^\s<>\"']+|\b(?:" + "|".join(re.escape(s) for s in SHORTENERS) + r")/[^\s<>\"']+|"
    r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:" + "|".join(sorted(RISKY_TLDS)) + r")\b(?:/[^\s<>\"']*)?", re.I)
UPI_RE = re.compile(r"upi://[a-z]+\?[^\s]+", re.I)


def extract_urls(text: str, limit: int = 3):
    seen, out = set(), []
    for m in URL_RE.finditer(text):
        u = m.group(0).rstrip(".,;:!?)")
        if u.lower() not in seen:
            seen.add(u.lower()); out.append(u)
    return out[:limit]


async def scan_sms(text: str, db: Session) -> dict:
    flags, hl, cats, details = [], [], [], {}
    for code, cat, pts, title, expl, pattern, negatable in SMS_RULES:
        for m in re.finditer(pattern, text, F):
            if negatable and NEG.search(text[max(0, m.start() - 40):m.start()]):
                continue
            flags.append(flag(code, title, pts, expl, cat)); cats.append(cat)
            hl.append({"start": m.start(), "end": m.end(), "text": m.group(0), "reason": title})
            break
    # UPI payloads embedded in text
    for m in UPI_RE.finditer(text):
        up = scan_upi(m.group(0), db)
        flags += [f for f in up["flags"]]; cats += up["categories"]; details["upi"] = up["details"]
        hl.append({"start": m.start(), "end": m.end(), "text": m.group(0), "reason": "UPI payment string"})
    # ML
    prob, terms = mlmodels.sms_probability(text)
    details["ml_probability"] = None if prob is None else round(prob, 3)
    for t in terms:
        pat = re.compile(r"\b" + r"\s+".join(map(re.escape, t.split())) + r"\b", re.I)
        m = pat.search(text)
        if m and not any(h["start"] <= m.start() < h["end"] for h in hl):
            hl.append({"start": m.start(), "end": m.end(), "text": m.group(0), "reason": "scam-associated wording (ML)"})
    # Embedded URLs
    urls = extract_urls(text)
    url_results = await asyncio.gather(*[scan_url(u, db, deep=True) for u in urls]) if urls else []
    details["urls"] = [{"url": u, "score": r["score"], "verdict": r["verdict"]} for u, r in zip(urls, url_results)]
    url_boost = 0
    for u, r in zip(urls, url_results):
        hl += span(text, u, f"link: {r['verdict']}") if r["score"] >= 30 else []
        if r["score"] >= 30:
            url_boost = max(url_boost, r["score"] * 0.5)
            flags.append(flag("bad_link", f"Suspicious link ({r['verdict']})", round(r["score"] * 0.5), f"The link '{u}' scored {r['score']}/100: " + "; ".join(f['title'] for f in r["flags"][:3]), "phishing_url"))
            cats += r["categories"] or ["phishing_url"]
    if urls and not any(f["code"] == "bad_link" for f in flags):
        pass
    rule_pts = sum(f["points"] for f in flags if f["code"] != "bad_link")
    score = ml_points(prob) + rule_pts + url_boost
    if prob is not None and prob > 0.7:
        flags.append(flag("ml_sms", "ML model: wording matches known scams", round(prob * 15), f"The text classifier rates this message {round(prob * 100)}% scam-like.", "scam_text")); cats.append("scam_text")
    # de-duplicate overlapping highlights
    hl.sort(key=lambda h: (h["start"], -h["end"])); merged = []
    for h in hl:
        if merged and h["start"] < merged[-1]["end"]:
            continue
        merged.append(h)
    return finalize("sms", score, flags, merged, cats, details)


# ---------------------------------------------------------------- UPI
VPA_RE = re.compile(r"^[A-Za-z0-9._\-]{2,64}@[A-Za-z][A-Za-z0-9]{1,30}$")
SCAM_NOTES = ["refund", "prize", "lottery", "kyc", "reward", "cashback", "winner", "gift", "claim", "verification", "unlock"]


def scan_upi(payload: str, db: Session) -> dict:
    flags, hl, cats = [], [], []
    p = urlparse(payload.strip())
    q = {k.lower(): unquote(v[0]) for k, v in parse_qs(p.query).items()}
    action = (p.netloc or "").lower()
    vpa, name, amount, note = q.get("pa", ""), q.get("pn", ""), q.get("am", ""), q.get("tn", "")
    details = {"action": action, "payee_vpa": vpa, "payee_name": name, "amount": amount, "note": note, "currency": q.get("cu", "")}
    if vpa and (blacklisted(db, vpa) or blacklisted(db, vpa.split("@")[0] + "@" + vpa.split("@")[-1])):
        f = flag("blacklisted_vpa", "Payee is a known scam account", 100, "This UPI ID was reported and verified as fraudulent.", "upi_fraud")
        return finalize("upi", 100, [f], span(payload, vpa, "blacklisted payee"), ["upi_fraud", "blacklisted"], details)
    score = 5
    if action == "collect":
        flags.append(flag("collect", "'Collect' request — you would PAY", 35, "A collect request pulls money FROM you. Never approve one to 'receive' a refund or prize.", "upi_fraud")); cats.append("upi_fraud")
    if not vpa:
        flags.append(flag("no_vpa", "No payee address", 20, "The payment string has no payee UPI ID.", "upi_fraud"))
    elif not VPA_RE.match(vpa):
        flags.append(flag("bad_vpa", "Malformed payee UPI ID", 15, f"'{vpa}' is not a valid UPI address format.", "upi_fraud")); hl += span(payload, vpa, "malformed VPA")
    if note and any(k in note.lower() for k in SCAM_NOTES):
        k = next(k for k in SCAM_NOTES if k in note.lower())
        flags.append(flag("scam_note", f"Payment note mentions '{k}'", 25, "Scam QR codes often carry lures like refund/prize/KYC in the note.", "upi_fraud")); cats.append("upi_fraud"); hl += span(payload, k, "lure word")
    local = vpa.split("@")[0].lower()
    low_name = name.lower()
    for b in BRANDS + ["bank", "government", "customs", "police", "electricity", "kyc", "support", "helpdesk"]:
        if b in low_name and b not in local:
            flags.append(flag("name_mismatch", "Payee name does not match the UPI ID", 25, f"Payee name claims '{b}' but the UPI ID '{vpa}' has no such connection. Organisations rarely collect via personal-looking VPAs.", "impersonation")); cats.append("impersonation"); break
    try:
        if amount and float(amount) >= 20000:
            flags.append(flag("large_amount", f"Large pre-filled amount ₹{amount}", 10, "Double-check the amount; scammers pre-fill big values.", "upi_fraud"))
    except ValueError:
        flags.append(flag("bad_amount", "Invalid amount", 10, "The amount is not a valid number.", "upi_fraud"))
    score += sum(f["points"] for f in flags)
    return finalize("upi", score, flags, hl, cats, details)


# ---------------------------------------------------------------- QR
async def scan_qr(payload: str, db: Session) -> dict:
    s = payload.strip()
    if s.lower().startswith("upi://"):
        r = scan_upi(s, db); r["details"]["qr_type"] = "upi"
    elif re.match(r"^(https?://|www\.)", s, re.I) or (URL_RE.fullmatch(s) is not None):
        r = await scan_url(s, db); r["details"]["qr_type"] = "url"
    else:
        r = await scan_sms(s, db); r["details"]["qr_type"] = "text"
    r["kind"] = "qr"
    r["details"]["decoded_payload"] = s[:500]
    return r
