# Kavach — ScamShield

Kavach (ScamShield) is a security-focused application for inspecting suspicious URLs, SMS/WhatsApp scam messages, and QR / UPI payment requests before a user interacts with them.

It combines rule-based checks with a machine-learning signal to produce a risk score, a Safe / Suspicious / High Risk verdict, and plain-language explanations for detected warning signs.

## Key capabilities
- URL, message, and QR / UPI payload inspection.
- Risk scoring from 0 to 100 with three verdict levels.
- Explanations and highlighted suspicious phrases.
- Domain-age and redirect inspection with network safety checks.
- Browser-side QR decoding; only the extracted text is sent for analysis.
- Community reports with moderation workflows.
- User authentication and admin provisioning through environment configuration.

## Technology
- Frontend: React, Vite, Tailwind CSS, Recharts, jsQR
- Backend: Python, FastAPI, SQLAlchemy
- ML: Python training scripts and joblib models
- Data: SQLite for development; PostgreSQL intended for production

## Repository layout
- backend/ — FastAPI application, persistence, scanning, and tests
- frontend/ — React interface and QR decoding
- ml/ — data generation, model training, and evaluation artefacts
- docs/ — project documentation
- render.yaml and .env.example — deployment/configuration references

## Run locally
Install Python 3 and Node.js. Use .env.example as a configuration reference and never commit real credentials.

Install backend dependencies and train the local models:
pip install -r backend/requirements.txt
python ml/train.py

Start the backend from the backend directory:
uvicorn app.main:app --reload

Start the frontend from the frontend directory:
npm install
npm run dev

The API documentation is normally available at http://localhost:8000/docs and the frontend at http://localhost:5173.

## Security design notes
- Redirect inspection restricts destinations to globally routable addresses and limits redirect hops.
- QR images are decoded in the browser; the application sends the decoded payload rather than opening the link.
- Passwords are hashed, JWTs expire, and administrative access is provisioned through environment configuration.
- Configure CORS, secrets, database credentials, and deployment networking before exposing an instance.

## Model limitations
The current training data is synthetic and pattern-generated. High scores on synthetic or hand-authored benchmark cases do not establish real-world phishing detection accuracy. Production use requires independent representative datasets, false-positive/false-negative analysis, monitoring, and regular model updates.

Other production considerations include distributed rate limiting, stronger token lifecycle controls, DNS-rebinding-resistant network enforcement, and a full security review.

## Tests
From the backend directory, run: python -m pytest tests -q

## Disclaimer
Kavach is an educational security project. It can help surface warning signs but cannot guarantee that a link, message, or payment request is safe. Verify sensitive requests through trusted official channels.
