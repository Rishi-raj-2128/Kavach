# 🛡️ ScamShield

A unified **pre-click** inspector for **phishing URLs**, **SMS/WhatsApp scam messages**, and **QR / UPI payment requests** — with a 0–100 risk score, a 3-tier verdict (`Safe` / `Suspicious` / `High Risk`), highlighted suspicious phrases and plain-English reasons for every red flag.

## Why it exists (gaps it targets)
| Gap in existing tools | ScamShield |
|---|---|
| URL-only checkers; messages and QR codes handled elsewhere | One scanner: URL + SMS/UPI + QR |
| Blacklists miss zero-day links | Lexical ML + typosquat distance + domain age (RDAP) + redirect inspection |
| Cryptic analyst-only scores | Explainable output: highlighted text + per-flag explanations |
| No local KYC / courier / electricity / UPI-collect awareness | Indian + global scam rules, `upi://` parsing, "scan to receive money" detection |
| No community feedback loop | Reports → moderator approval → blacklist |

## Architecture
```
ml/        data generators, training scripts, saved .joblib models (<1 MB total), metrics.json
backend/   FastAPI: /auth /scan/{url,sms,qr} /reports /admin /analytics  (SQLAlchemy; SQLite dev / Postgres prod)
frontend/  React + Vite + Tailwind + Recharts + jsQR
```
**Scoring** = rule points (each with an explanation) + a damped ML signal (0 pts below 30% model confidence, up to 35 at 100%), capped at 100. Verdicts: `<30` Safe · `30–59` Suspicious · `≥60` High Risk. Verified allowlisted domains (e.g. `google.com`) short-circuit to Safe, and cannot be blacklisted by admins.

**Network safety** — RDAP age lookup: 2 s timeout, 24 h DB cache, graceful skip on failure. Redirect inspection: `HEAD` only, ≤3 hops, every hop's host must resolve to globally-routable IPs only (blocks localhost/private/link-local/metadata addresses).

**QR** is decoded **in the browser** (`jsQR` after canvas grayscale/contrast stretch, with threshold retries). The image never leaves the device; only decoded text is sent for analysis, and the link is never opened.

## Quick start
```bash
# 1. models
pip install -r backend/requirements.txt
python ml/train.py

# 2. backend  (copy .env.example -> backend/.env first; set ADMIN_USERNAME/PASSWORD to get an admin)
cd backend && uvicorn app.main:app --reload          # http://localhost:8000/docs

# 3. frontend
cd frontend && npm install && npm run dev            # http://localhost:5173
```
CI: copy `docs/ci.yml.example` to `.github/workflows/ci.yml` to enable GitHub Actions.

Tests: `cd backend && python -m pytest tests -q` (add `-s tests/test_benchmark.py` for the benchmark report).

## API
| Endpoint | Auth | Purpose |
|---|---|---|
| `POST /scan/url` `{url}` · `/scan/sms` `{text}` · `/scan/qr` `{payload}` | optional (logged to history if signed in) | scan |
| `GET /scan/history` | user | personal history |
| `POST /auth/register` · `/auth/login` · `GET /auth/me` | – | JWT auth (roles `user`/`admin`; admin only via env bootstrap) |
| `POST /reports` · `GET /reports` · `POST /reports/{id}/upvote` | user / public / user | community feed (approved only) |
| `GET /admin/reports` · `POST /admin/reports/{id}/approve\|reject` · `GET /admin/blacklist` | admin | moderation |
| `GET /analytics/summary` | public (aggregates only) | dashboard data |

## Security hardening
bcrypt hashing · JWT with expiry · role never accepted from clients · strict Pydantic validation and length caps · per-IP sliding-window rate limits (general / scan / auth) · SSRF guard · CORS allow-list · security headers · no secrets in repo (`.env.example`) · React escapes all output (no `dangerouslySetInnerHTML`).

## Deployment
1. **DB** — create a Neon/Supabase Postgres, copy the connection string.
2. **Backend (Render)** — "New → Blueprint" using `render.yaml` (or Railway with `backend/Procfile`). Set `DATABASE_URL`, `CORS_ORIGINS`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`. The build step trains the models.
3. **Frontend (Vercel)** — root dir `frontend`, env `VITE_API_URL=https://<your-render-url>`. `vercel.json` handles SPA routing.

## ⚠️ Honest limitations
- **Models are trained on synthetic, pattern-generated data** (`ml/data_gen.py`) — no public dataset is bundled. The URL model's 100 % test score only shows the synthetic classes are separable; the SMS model scores ~98 % on held-out *templates*. **Neither measures real-world accuracy.** For production, retrain on PhishTank/OpenPhish URLs and a real SMS-phishing corpus (swap data loading in `ml/train.py`).
- The **50-case benchmark** (`backend/tests/benchmark_cases.py`) was hand-written by the same author as the rules, so its 100 % is a regression suite, not an independent evaluation.
- The redirect inspector validates DNS before each request but cannot pin the resolved IP (DNS-rebinding TOCTOU); for hardened deployments, run it in an egress-restricted network.
- Rate limiting is in-memory per process; use Redis for multi-instance deployments. JWTs live in `localStorage`; consider httpOnly cookies for higher-security deployments.
- Allowlist and brand lists are small and curated by hand.
