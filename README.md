# FIRSTGEAR 360 — Intelligent Driving School Management Ecosystem

> *"One Platform. Every Journey. Smarter Driving."*

FirstGear 360 is a full-stack driving school management platform uniting **Students**, **Instructors**, and **Administrators** across three distinctly designed, role-isolated portals backed by FastAPI, SQLAlchemy (29 normalized relational tables), Alembic, PostgreSQL (with local SQLite dev fallback), and optional local Ollama AI inference (`gemma4:e2b` / `qwen2.5:3b`).

## Architecture Overview

- **Frontend (`frontend/`)**: Next.js 15, React 19, TypeScript, Tailwind CSS, Framer Motion, Lucide React, Recharts, React Hook Form + Zod. Visual identity "Asphalt & Ignition" — see `frontend/DESIGN.md` (tokens, layered stylesheets under `src/styles/`, self-hosted variable fonts, media registry).
  - **Student Portal (`/student/*`)** — "Open Road": warm chalk, ignition orange, image-led and personal.
  - **Instructor Workspace (`/instructor/*`)** — "Cockpit": cool greys, instrument blue, dense run sheet and scoring console.
  - **Admin Console (`/admin/*`)** — "Control Tower": dark operations console, Recharts analytics, Kanban registration queue, immutable audit log.
- **Backend (`backend/`)**: FastAPI, SQLAlchemy 2, Pydantic v2, Alembic, bcrypt password hashing, JWT access + refresh tokens (Bearer + HttpOnly cookies), atomic slot booking transactions (`SELECT ... FOR UPDATE` on PostgreSQL + `UNIQUE(time_slot_id)`), and secure document uploads.
- **AI Service (`backend/app/ai/`)**: Local Ollama client (`gemma4:e2b` / `qwen2.5:3b`) with verified backend tool calls (`tool_list_courses`, `tool_create_registration`, `tool_get_available_slots`, `tool_get_student_evaluation_summary`) and deterministic guided fallback when Ollama is offline. Never invents fees, availability, approvals, eligibility, or test dates.

## Seeded Demo Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| **Student** | `student@firstgear360.com` | `Student@123` |
| **Instructor** | `instructor@firstgear360.com` | `Instructor@123` |
| **Admin** | `admin@firstgear360.com` | `Admin@123` |

## Quick Start (Docker Compose — PostgreSQL)

```bash
cp .env.example .env
# Edit .env with strong SECRET_KEY, REFRESH_SECRET_KEY, and POSTGRES_PASSWORD
docker compose up --build
```

To also start local Ollama inside Docker:

```bash
docker compose --profile ai up --build
docker exec -it firstgear360-ollama ollama pull gemma4:e2b
```

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Swagger / OpenAPI Docs: `http://localhost:8000/docs`
- AI Health Check: `http://localhost:8000/api/v1/ai/health`

## Local Development (Without Docker)

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows (or `source .venv/bin/activate` on Linux/macOS)
pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Run Automated Backend Tests

```bash
cd backend
pytest -v
```

## External Integrations (Optional)

All optional integrations degrade honestly without fabricated statuses:
- **Ollama AI**: Set `OLLAMA_BASE_URL` and `OLLAMA_MODEL`. When unreachable, `/api/v1/ai/health` reports `mode: "guided_fallback"` while the conversational registration workflow continues to operate using live database data.
- **Payments**: Defaults to `PAYMENT_PROVIDER=manual` (no raw card data stored). Configure `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` to integrate online payments.
- **Notifications**: In-app notifications are active by default. Set `SMTP_HOST` or `WHATSAPP_API_TOKEN` for external delivery.
- **GPS Tracking**: Vehicles display `Not connected` unless a real `gps_device_id` feed is connected.
