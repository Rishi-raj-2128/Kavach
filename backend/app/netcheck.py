"""SSRF-safe redirect inspection and RDAP domain-age lookup (strict timeouts, DB cache, graceful fallback)."""
import asyncio
import ipaddress
import socket
from datetime import datetime, timedelta, timezone
import httpx
from sqlalchemy.orm import Session
from . import config
from .models import DomainCache, now

MAX_HOPS = 3
HTTP_TIMEOUT = 3.0


def host_is_public(host: str) -> bool:
    """True only if every resolved address is a globally routable IP."""
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError):
        return False
    if not infos:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global or ip.is_multicast:
            return False
    return True


async def inspect_redirects(url: str) -> dict:
    """Follow up to 3 redirects with HEAD only; block private/local targets at every hop.
    Returns {"chain": [urls], "blocked": bool, "error": str|None}."""
    from urllib.parse import urljoin, urlparse
    chain, cur = [url], url
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=False, verify=True) as client:
        for _ in range(MAX_HOPS + 1):
            p = urlparse(cur)
            if p.scheme not in ("http", "https") or not p.hostname:
                return {"chain": chain, "blocked": True, "error": "unsupported scheme"}
            if not await asyncio.to_thread(host_is_public, p.hostname):
                return {"chain": chain, "blocked": True, "error": "non-public or unresolvable host"}
            try:
                r = await client.head(cur, headers={"User-Agent": "ScamShield-Inspector/1.0"})
            except httpx.HTTPError as e:
                return {"chain": chain, "blocked": False, "error": type(e).__name__}
            loc = r.headers.get("location")
            if r.status_code in (301, 302, 303, 307, 308) and loc:
                if len(chain) > MAX_HOPS:
                    return {"chain": chain, "blocked": False, "error": "too many redirects"}
                cur = urljoin(cur, loc)
                chain.append(cur)
                continue
            return {"chain": chain, "blocked": False, "error": None}
    return {"chain": chain, "blocked": False, "error": "too many redirects"}


def _parse_age(data: dict) -> float | None:
    for ev in data.get("events", []):
        if ev.get("eventAction") == "registration":
            try:
                d = datetime.fromisoformat(ev["eventDate"].replace("Z", "+00:00"))
                return max(0.0, (datetime.now(timezone.utc) - d).total_seconds() / 86400)
            except (ValueError, KeyError):
                return None
    return None


async def domain_age_days(domain: str, db: Session) -> float | None:
    """RDAP lookup with 2s timeout and 24h DB cache. Returns None when unavailable."""
    cached = db.get(DomainCache, domain)
    if cached and now() - cached.fetched_at < timedelta(hours=24):
        return cached.age_days
    if not config.ENABLE_NETWORK_CHECKS:
        return None
    age = None
    try:
        async with httpx.AsyncClient(timeout=config.RDAP_TIMEOUT, follow_redirects=True) as c:
            r = await asyncio.wait_for(c.get(f"https://rdap.org/domain/{domain}"), timeout=config.RDAP_TIMEOUT)
            if r.status_code == 200:
                age = _parse_age(r.json())
    except (httpx.HTTPError, asyncio.TimeoutError, ValueError):
        return None  # don't cache failures
    if cached:
        cached.age_days, cached.fetched_at = age, now()
    else:
        db.add(DomainCache(domain=domain, age_days=age, fetched_at=now()))
    db.commit()
    return age
