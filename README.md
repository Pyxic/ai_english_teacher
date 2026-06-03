# AI English Teacher

An AI-powered English learning app that generates personalized lessons, runs realtime voice practice with a teacher agent, and turns completed lessons into reports and vocabulary tracking.

The project includes a FastAPI backend, a Vite/React frontend, LiveKit voice sessions, Celery background jobs, async PostgreSQL persistence, and local infrastructure support through Docker Compose.

## Architecture

```text
+------------------------------------------------------------+
| Frontend (React + Vite)                                    |
| +------------+  +--------------+  +----------------------+ |
| | Onboarding |  | Lesson Queue |  | Voice Session UI     | |
| | Profile    |  | Reports      |  | Vocabulary Bank      | |
| +-----+------+  +------+-------+  +----------+-----------+ |
+-------|----------------|---------------------|-------------+
        | HTTP API       |                     | LiveKit room
+-------+----------------+---------------------+-------------+
| Backend (FastAPI)                                           |
| +------------+  +--------------+  +----------------------+ |
| | Auth/Users |  | Lesson API   |  | Vocabulary API       | |
| +-----+------+  +------+-------+  +----------+-----------+ |
|       |                |                     |             |
| +-----+------+  +------+-------+  +----------+-----------+ |
| | PostgreSQL |  | Celery Jobs  |  | LiveKit Agent        | |
| | SQLAlchemy |  | Reports      |  | Voice Teacher        | |
| +------------+  +------+-------+  +----------+-----------+ |
+------------------------|---------------------|-------------+
                         |                     |
                  +------+-------+      +------+------+
                  | RabbitMQ     |      | LiveKit     |
                  +--------------+      +-------------+
```

## Features

- Personalized lesson generation from learner profile, goals, level, weak areas, and interests.
- Realtime English practice through a LiveKit teacher agent.
- Lesson task completion, dialog persistence, grammar corrections, and vocabulary capture.
- Post-lesson reports generated asynchronously.
- Vocabulary bank with learning status and usage context.
- Authentication, onboarding, editable profile, protected routes, and dashboard flow.
- Health endpoints for PostgreSQL, Redis, and RabbitMQ.

## How It Works

1. A user registers and completes onboarding with their English level, goals, interests, and preferred lesson settings.
2. The backend creates lesson generation jobs and uses an LLM workflow to plan and persist future lessons.
3. The frontend shows the user's lesson queue and opens a selected lesson.
4. For voice practice, the backend creates a LiveKit session token for the specific lesson and user.
5. The LiveKit teacher agent loads lesson context, guides the student, records useful vocabulary, notes repeated grammar issues, and marks lesson tasks complete.
6. When the lesson ends, the backend persists the transcript context and queues report analysis.
7. The student can review the lesson report and continue tracking vocabulary in the vocabulary bank.

## Project Structure

- `backend/`: FastAPI app, SQLAlchemy models, Alembic migrations, Celery tasks, LiveKit agent code, and backend tests.
- `frontend/`: React 18, TypeScript, Vite, Tailwind CSS, and shadcn-compatible UI primitives.
- `docs/`: product and implementation notes.
- `openspec/`: active and archived OpenSpec change documents.
- `.github/workflows/ci.yml`: backend and frontend CI checks.

## Quick Start: Local Development

### Prerequisites

- Python 3.13
- `uv`
- Node.js 22
- Docker and Docker Compose
- PostgreSQL, Redis, RabbitMQ, and LiveKit credentials or local equivalents

### 1. Install dependencies

```bash
make install
```

### 2. Configure environment

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Edit `backend/.env` and set at least:

```bash
JWT_SECRET=replace-with-a-long-random-local-secret
LIVEKIT_URL=http://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
```

Set one or more LLM provider keys depending on the flows you run:

```bash
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
OPENAI_API_KEY=
XAI_API_KEY=
GROQ_API_KEY=
```

The background lesson workflows support `google`, `openai`, and `anthropic` providers. They default to Gemini and can be tuned independently:

```bash
LESSON_GENERATION_LLM_PROVIDER=google
LESSON_GENERATION_STRICT_MODEL=gemini-3.5-flash
LESSON_GENERATION_CREATIVE_MODEL=gemini-3.5-flash
LESSON_REPORT_LLM_PROVIDER=google
LESSON_REPORT_LLM_MODEL=gemini-3.5-flash
```

### 3. Start local infrastructure

If PostgreSQL and Redis are already running locally, start only RabbitMQ:

```bash
cd backend && make rabbit-up
```

If you want Docker Compose to run all backend dependencies:

```bash
cd backend && make services-up
```

### 4. Run the backend

```bash
make dev-backend
```

API docs are available at http://localhost:8000/api/docs.

### 5. Run the frontend

```bash
make dev-frontend
```

The Vite dev server defaults to http://localhost:5173.

## Voice Lessons

Voice lessons require LiveKit credentials. For local development, you can run a local LiveKit server if the `livekit-server` CLI is installed:

```bash
cd backend && make livekit-server
```

Run the teacher agent worker in another shell:

```bash
cd backend && make run-voice-agent
```

The realtime teacher agent currently supports the cascade pipeline:

```bash
REALTIME_VOICE_PIPELINE_MODE=cascade
REALTIME_STT_PROVIDER=groq
REALTIME_STT_MODEL=whisper-large-v3-turbo
REALTIME_LLM_PROVIDER=google
REALTIME_LLM_MODEL=gemini-2.5-flash
REALTIME_LANGUAGE=en
REALTIME_TTS_CLOUD_MODEL=xai/tts-1
REALTIME_TTS_VOICE=ara
```

For local Piper TTS, place model files outside the repository and configure:

```bash
TTS_PROVIDER=piper
PIPER_MODEL_PATH=/absolute/path/to/en_US-lessac-medium.onnx
PIPER_CONFIG_PATH=/absolute/path/to/en_US-lessac-medium.onnx.json
```

Use `TTS_PROVIDER=cloud` to use the default cloud TTS flow.

## Background Jobs

Celery handles background work such as lesson report analysis. Start a worker when testing background flows:

```bash
cd backend && make celeryworker
```

RabbitMQ is required for Celery. Use `make rabbit-up` when only RabbitMQ is missing locally.

## Configuration

Backend settings are read from environment variables without a prefix. See `backend/.env.example` for the full template.

| Variable | Required | Description |
|---|---:|---|
| `JWT_SECRET` | Yes | Secret used to sign JWT access and refresh tokens. |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASS`, `DB_BASE` | Yes | PostgreSQL connection settings. |
| `REDIS_HOST`, `REDIS_PORT` | Yes | Redis connection settings. |
| `RABBIT_HOST`, `RABBIT_PORT`, `RABBIT_USER`, `RABBIT_PASS` | Yes | RabbitMQ connection settings. |
| `LIVEKIT_URL` | Yes | LiveKit server URL used by voice sessions. |
| `LIVEKIT_API_KEY` | Yes | LiveKit API key. |
| `LIVEKIT_API_SECRET` | Yes | LiveKit API secret. |
| `ANTHROPIC_API_KEY` | No | LLM provider key for generation/report flows that use Anthropic. |
| `GEMINI_API_KEY` | No | LLM provider key for generation/report flows that use Gemini. |
| `OPENAI_API_KEY` | No | LLM provider key for generation/report flows that use OpenAI. |
| `XAI_API_KEY` | No | Optional xAI provider key. |
| `GROQ_API_KEY` | No | Optional Groq provider key. |
| `LESSON_GENERATION_*`, `LESSON_REPORT_*` | No | Background lesson LLM provider (`google`, `openai`, `anthropic`), model, and temperature settings. |
| `REALTIME_VOICE_PIPELINE_MODE` | No | Supported value is `cascade`. |
| `REALTIME_STT_*`, `REALTIME_LLM_*`, `REALTIME_LANGUAGE`, `REALTIME_TTS_*` | No | Current LiveKit cascade pipeline model and voice settings. |
| `TTS_PROVIDER` | No | `cloud` or `piper`. |
| `PIPER_MODEL_PATH` | Piper only | Local Piper voice model path. |

Frontend configuration:

| Variable | Required | Description |
|---|---:|---|
| `VITE_API_BASE_URL` | Yes | Backend API base URL, for example `http://127.0.0.1:8000/api`. |

## Development Commands

```bash
make backend-check       # Ruff format check, Ruff lint, Mypy, Pytest
make frontend-check      # ESLint, Vitest, production build
make secret-scan         # Full-history Gitleaks scan
make check               # Backend and frontend checks
make pre-commit-install  # Install repository-level pre-commit hooks
make pre-commit          # Run all pre-commit hooks
```

## Secret Scanning

CI runs Gitleaks on every push and pull request. The checkout uses full history so the scanner can detect credentials committed outside the latest diff.

Before the first public push, run a full-history local scan from the repository root:

```bash
make secret-scan
```

If it reports a real credential, rotate the credential first, then remove it from Git history before publishing the repository.

## Dependency Updates

Dependabot checks backend `uv` dependencies in `backend/pyproject.toml` and `backend/uv.lock`, and frontend npm dependencies in `frontend/package.json` and `frontend/package-lock.json`. It runs weekly on Monday morning and groups dependency updates by area.

Backend-only commands:

```bash
cd backend
make migration MSG=add_feature
make migrate
make rabbit-up
make services-up
make celeryworker
make run-voice-agent
```

## Testing

Backend tests require PostgreSQL, Redis, and RabbitMQ. Use your local services or start the Compose stack:

```bash
cd backend
make services-up
make check
```

Frontend tests and build:

```bash
make frontend-check
```

## Debugging

| Problem | Solution |
|---|---|
| Backend cannot connect to RabbitMQ | Run `cd backend && make rabbit-up` and confirm `RABBIT_HOST=localhost`. |
| Backend cannot connect to PostgreSQL | Check `DB_HOST`, `DB_PORT`, credentials, and pending Alembic migrations. |
| Frontend API calls fail | Check `frontend/.env` and `VITE_API_BASE_URL`. |
| Voice session cannot connect | Check `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, and that the teacher agent worker is running. |
| Lesson generation does not finish | Check LLM provider keys and Celery worker logs. |
| Report is missing after lesson completion | Start `make celeryworker` and inspect RabbitMQ/Celery logs. |

## Tech Stack

- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic, Celery.
- **AI workflows:** LangGraph, LLM provider integrations, LiveKit Agents.
- **Realtime voice:** LiveKit, Silero VAD, cloud or local Piper TTS.
- **Data:** PostgreSQL, Redis, RabbitMQ.
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, shadcn-compatible primitives, TanStack Query.
- **Tooling:** uv, Ruff, Mypy, Pytest, ESLint, Vitest, GitHub Actions, pre-commit.

## License

MIT. See [LICENSE](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development workflow, commit expectations, and pull request requirements.
