"""Lexical URL feature extraction (20 features) shared by the API and the ML training scripts."""
import ipaddress
import re
from urllib.parse import urlparse, parse_qs
from .allowlist import BRANDS, registered_domain, ALLOWLIST, OFFICIAL

RISKY_TLDS = {"xyz", "top", "click", "loan", "work", "gq", "tk", "ml", "cf", "ga", "icu", "buzz", "rest", "monster", "cyou", "support", "zip", "mov", "live", "online", "site", "shop"}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "ow.ly", "shorturl.at", "tiny.cc", "rebrand.ly", "s.id", "bit.do", "t.ly"}
KEYWORDS = ["login", "signin", "verify", "secure", "account", "update", "kyc", "bank", "confirm", "password", "wallet", "free", "bonus", "refund", "claim", "otp", "suspend", "unlock", "customs", "redeem", "reward"]

FEATURE_NAMES = [
    "url_length", "host_length", "path_length", "num_dots", "subdomain_depth", "has_ip_host", "is_https", "risky_tld",
    "is_shortener", "has_at_symbol", "num_hyphens_host", "num_digits_host", "num_special_path", "has_punycode",
    "brand_misuse", "gov_impersonation", "agency_hits", "typosquat_dist", "num_params", "keyword_count", "digit_ratio", "has_port", "double_slash_path",
]


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


_HOMOGLYPH = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "4": "a", "7": "t", "$": "s"})


def normalize_label(label: str) -> str:
    return label.translate(_HOMOGLYPH).replace("rn", "m").replace("vv", "w")


def normalize_url(raw: str) -> str:
    raw = raw.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw):
        raw = "http://" + raw
    return raw


def parse(raw: str):
    url = normalize_url(raw)
    p = urlparse(url)
    host = (p.hostname or "").lower()
    return url, p, host


def is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def typosquat(host: str):
    """Closest brand lookalike for a non-allowlisted domain -> (brand, distance); (None, 9) if none.
    Homoglyph-exact matches (g00gle -> google) get distance 0; near misses (paypall) get 1-2."""
    reg = registered_domain(host)
    if reg in ALLOWLIST or is_ip(host):
        return None, 9
    best, dist = None, 9
    for tok in [t for t in re.split(r"[-.]", reg.split(".")[0]) if len(t) >= 4]:
        norm = normalize_label(tok)
        for b in BRANDS:
            if len(b) < 4 or tok == b:
                continue
            d = 0 if norm == b else min(levenshtein(tok, b), levenshtein(norm, b))
            if d <= 2 and d < dist:
                best, dist = b, d
    return best, dist


def find_brand(host: str, path: str):
    """Brand/organisation named in the host or path of a link that is NOT that organisation's verified domain."""
    reg = registered_domain(host)
    if reg in ALLOWLIST or is_ip(host):
        return None
    label = reg.split(".")[0]
    rest = host[: -len(reg)] if host.endswith(reg) else host
    hay = f"{rest} {label} {path}".lower()
    tokens = set(re.split(r"[^a-z0-9]+", hay))
    risky = reg.rsplit(".", 1)[-1] in RISKY_TLDS
    for b in BRANDS:
        if label == b and not risky:
            continue
        if b in tokens or (len(b) >= 6 and b in hay):
            return b
    return None


GOV_RE = re.compile(r"gov(?:t|-?in)?(?![a-z])")   # gov, govt, gov-in, govin (but not govind / government-word)
AGENCY = ["excise", "customs", "cbic", "cbec", "cbdt", "incometax", "parivahan", "passport", "ministry", "police", "cybercell",
          "yojana", "sarkari", "pmkisan", "epfo", "treasury", "gst"]


def is_official_gov(reg: str) -> bool:
    return reg.endswith((".gov.in", ".nic.in", ".mil.in")) or reg in ("gov.in", "nic.in") or reg.endswith(".gov")


def gov_impersonation(host: str) -> int:
    """Government-style naming on a domain that is NOT .gov.in / .nic.in (e.g. centralexcisegov.in, gov.in.evil.com)."""
    reg = registered_domain(host)
    if is_ip(host) or is_official_gov(reg) or reg in ALLOWLIST:
        return 0
    return int(bool(GOV_RE.search(reg.split(".")[0])) or ".gov.in." in host + "." or ".nic.in." in host + ".")


def agency_hits(host: str) -> int:
    reg = registered_domain(host)
    if is_ip(host) or is_official_gov(reg) or reg in ALLOWLIST:
        return 0
    toks = set(re.split(r"[^a-z0-9]+", host.lower()))
    return sum(1 for w in AGENCY if (w in host.lower() if len(w) >= 5 else w in toks))


def brand_misuse(host: str, path: str) -> int:
    return int(find_brand(host, path) is not None)


def url_features(raw: str) -> dict:
    url, p, host = parse(raw)
    reg = registered_domain(host)
    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    path = p.path or ""
    labels = host.split(".")
    ip = is_ip(host)
    full = url.lower()
    digits = sum(c.isdigit() for c in full)
    _, dist = typosquat(host)
    return {
        "url_length": len(url),
        "host_length": len(host),
        "path_length": len(path) + len(p.query),
        "num_dots": host.count("."),
        "subdomain_depth": 0 if ip else max(0, len(labels) - len(reg.split("."))),
        "has_ip_host": int(ip),
        "is_https": int(p.scheme == "https"),
        "risky_tld": int(tld in RISKY_TLDS),
        "is_shortener": int(reg in SHORTENERS),
        "has_at_symbol": int("@" in (p.netloc or "")),
        "num_hyphens_host": host.count("-"),
        "num_digits_host": sum(c.isdigit() for c in host),
        "num_special_path": sum(path.count(c) for c in "%=&_~") + len(re.findall(r"[^\w/.\-]", path)),
        "has_punycode": int("xn--" in host),
        "brand_misuse": brand_misuse(host, path),
        "gov_impersonation": gov_impersonation(host),
        "agency_hits": agency_hits(host),
        "typosquat_dist": dist,
        "num_params": len(parse_qs(p.query)),
        "keyword_count": sum(k in full for k in KEYWORDS),
        "digit_ratio": round(digits / max(1, len(full)), 4),
        "has_port": int(p.port not in (None, 80, 443)),
        "double_slash_path": int("//" in path),
    }


def feature_vector(raw: str) -> list:
    f = url_features(raw)
    return [f[n] for n in FEATURE_NAMES]
