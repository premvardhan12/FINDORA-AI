# FINDORA AI — The Lost & Found Detective

> **"WHAT'S LOST CAN BE FOUND."**  
> *"Lost Something? Let Intelligence Find It."*

FINDORA AI is a security-first, multimodal AI lost-and-found recovery platform built with **React + TypeScript + Tailwind CSS + Framer Motion + Recharts**, **FastAPI + Pydantic**, **Google Gemini API (`google-genai`)**, **Firebase Authentication**, **Cloud Firestore**, **Firebase Storage**, and **Google Cloud Run**.

---

## Core Architecture

- **Frontend (`frontend/`)**:
  - Futuristic dark/deep-purple cyber-intelligence UI (`#07070B`, `#0D0B14`, `#A855F7`, `#8B5CF6`, `#C084FC`) with interactive mouse-following glow, glassmorphism cards, animated counters, Recharts analytics, and `prefers-reduced-motion` accessibility support.
  - Multi-step Lost & Found reporting wizards (`Electronics`, `Bags`, `Documents`, `Clothing`, `Accessories`, `Books`, `Keys`, `Other`).
  - Authenticated image retrieval (`ProtectedImage`) using `Authorization: Bearer` headers (no tokens in URLs).
- **Backend (`backend/`)**:
  - **Controlled 5-Agent Orchestrator (`backend/app/agents/orchestrator.py`)**:
    1. **Agent 1 — Item Analysis Agent**: Multimodal item inspection via `google-genai` (`GEMINI_MODEL` configurable) + RGB palette extraction.
    2. **Agent 2 — Matching Agent**: Hybrid deterministic metadata scoring + Gemini comparison with application-side guardrails (AI scores are never blindly trusted; mismatched categories or implausible timelines cap final scores).
    3. **Agent 3 — Verification Agent**: Generates non-leading ownership verification questions from private finder notes without leaking answers, and calculates alignment scores visible exclusively to the finder.
    4. **Agent 4 — Notification Agent**: Persistent in-app alerts + optional verified SMTP email delivery.
    5. **Agent 5 — Recovery Coordinator**: Enforces explicit workflow state transitions with mandatory human approval before handover.
  - **Security Controls (`backend/app/security/`)**:
    - Server-side Firebase ID token verification (`firebase_admin.auth.verify_id_token`).
    - Strict image validation (magic bytes + Pillow verify/load), max size (`5 MB`), dimension capping, random server-side filenames, and complete **EXIF GPS/device metadata stripping**.
    - Found-item confidential fields (`distinguishing_features`, `exact_storage_location`, and unapproved found item photos) are strictly blocked from public feeds and non-owners.
    - Sliding-window rate limiting, request payload limits, CORS allowlist, security headers, and non-leaking error handlers.

---

## Project Structure

```text
├── backend/
│   ├── main.py                  # Cloud Run / Uvicorn ASGI entrypoint (0.0.0.0:$PORT)
│   ├── requirements.txt         # Pinned production dependencies
│   ├── requirements-dev.txt     # Test dependencies (pytest, httpx)
│   └── app/
│       ├── main.py              # FastAPI app factory, security middleware, SPA fallback
│       ├── core/                # Settings & redacting logger
│       ├── models/              # Strict Pydantic schemas & enums
│       ├── security/            # Firebase/JWT auth, EXIF stripper, sanitizer, rate limiter
│       ├── services/            # Firestore/SQLite repo, Firebase/local media, Gemini, matching, notifications
│       ├── agents/              # Controlled 5-agent orchestrator
│       ├── api/routes/          # REST endpoints (auth, items, matches, recovery, notifications, dashboard, health)
│       └── tests/               # Backend security, matching, privacy & workflow pytest suite
├── frontend/
│   ├── package.json
│   └── src/
│       ├── components/          # HeroScannerVisual, ImageDropzone, MatchCard, MouseGlow, ProtectedImage
│       ├── layouts/             # Responsive animated DashboardLayout
│       ├── pages/               # Landing, Auth, Overview, ReportLost/Found, MatchCenter, Reports, Recovery, Security, Settings
│       ├── hooks/               # AuthProvider (Firebase Auth + local_dev) & reduced-motion hook
│       ├── services/            # Firebase Web SDK init & typed API client
│       └── __tests__/           # Vitest + React Testing Library test suite
├── firestore.rules              # Least-privilege Firestore security rules
├── storage.rules                # Private Firebase Storage rules
├── Dockerfile                   # Multi-stage Cloud Run production container
├── .dockerignore
├── .env.example
└── .gitignore
```

---

## Local Development Setup

### 1. Environment Configuration
Copy `.env.example` to `.env` and fill in your values:
```bash
cp .env.example .env
```

- **Full Cloud Mode (Firebase + Firestore + Gemini)**:
  - Set `AUTH_BACKEND=firebase`, `STORAGE_BACKEND=firestore`, `MEDIA_BACKEND=firebase_storage`
  - Set `GEMINI_API_KEY=<your-server-side-key>` and `GEMINI_MODEL=gemini-2.5-flash`
  - Set `FIREBASE_PROJECT_ID`, `FIREBASE_STORAGE_BUCKET`, and `GOOGLE_APPLICATION_CREDENTIALS=/path/to/serviceAccount.json` (locally; Cloud Run uses ADC automatically)
  - Populate `VITE_AUTH_MODE=firebase` and `VITE_FIREBASE_*` public web app config values.
- **Local Sandbox Mode (Zero External Credentials Required for Local Dev)**:
  - Set `ENVIRONMENT=development`, `AUTH_BACKEND=local_dev`, `STORAGE_BACKEND=local_dev`, `MEDIA_BACKEND=local_dev`, `VITE_AUTH_MODE=local_dev`.
  - Uses local SQLite persistence, PBKDF2/HMAC JWT authentication, private disk image storage, and deterministic matching (transparently marked as `deterministic_only` until `GEMINI_API_KEY` is provided).
  - Note: Production (`ENVIRONMENT=production`) strictly rejects `local_dev` backends.

### 2. Run Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

### 3. Run Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Running Automated Tests

### Backend Tests (pytest — uses mocked Gemini responses, zero paid API calls)
```bash
cd backend
pytest -v
```

### Frontend Tests (Vitest + Testing Library) & Production Typecheck/Build
```bash
cd frontend
npm test
npm run build
```

---

## Google Cloud Run Deployment

1. **Deploy Firestore & Storage Security Rules**:
   ```bash
   firebase deploy --only firestore:rules,storage:rules
   ```
2. **Build & Push Container (or deploy directly from source)**:
   ```bash
   gcloud run deploy findora-ai \
     --source . \
     --region us-central1 \
     --allow-unauthenticated \
     --set-env-vars="ENVIRONMENT=production,AUTH_BACKEND=firebase,STORAGE_BACKEND=firestore,MEDIA_BACKEND=firebase_storage,GEMINI_MODEL=gemini-2.5-flash,FIREBASE_PROJECT_ID=<PROJECT_ID>,FIREBASE_STORAGE_BUCKET=<BUCKET>,CORS_ORIGINS=https://<YOUR_CLOUD_RUN_URL>" \
     --set-secrets="GEMINI_API_KEY=gemini-api-key:latest"
   ```
3. **IAM Permissions on Cloud Run Service Account**:
   - `roles/datastore.user` (Cloud Firestore read/write)
   - `roles/storage.objectAdmin` (Firebase Storage bucket access)
   - `roles/firebaseauth.viewer` (Firebase ID token verification)
   - `roles/secretmanager.secretAccessor` (Access `GEMINI_API_KEY` from Secret Manager)
4. **Verify Health Endpoint**:
   ```bash
   curl https://<YOUR_CLOUD_RUN_URL>/health
   ```
