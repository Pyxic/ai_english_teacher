# Backend

FastAPI backend for the AI English Teacher application. It owns authentication, learner profiles, lesson generation, lesson completion, vocabulary tracking, realtime LiveKit session tokens, background lesson analysis, and service health checks.

This README is backend-specific. For the full product overview and frontend instructions, see the repository root `README.md`.

## Requirements

- Python 3.12+
- `uv`
- Docker and Docker Compose for local PostgreSQL, Redis, and RabbitMQ
- LiveKit credentials for voice-session flows
- At least one LLM provider key for lesson generation and report analysis flows

## Quick Start

Run these commands from `backend/` unless noted otherwise.

```bash
make install
cp .env.example .env
make services-up
make migrate
make init-lessons
make dev
```

The API listens on `http://127.0.0.1:8000` by default. Swagger docs are available at `http://127.0.0.1:8000/api/docs`.

For full-stack local development, start the frontend from the repository root in a second shell:

```bash
make dev-frontend
```

## Configuration

Settings are defined in `config/settings.py` and loaded from environment variables without a prefix. The local `.env` file is read from `backend/.env`.

Start with:

```bash
cp .env.example .env
```

Set these values before running real flows:

```bash
JWT_SECRET=replace-with-a-long-random-local-secret
LIVEKIT_URL=http://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
```

Database, Redis, and RabbitMQ defaults match `docker-compose.yml`:

```bash
DB_HOST=localhost
DB_PORT=5432
DB_USER=backend
DB_PASS=backend
DB_BASE=backend

REDIS_HOST=localhost
REDIS_PORT=6379

RABBIT_HOST=localhost
RABBIT_PORT=5672
RABBIT_USER=guest
RABBIT_PASS=guest
RABBIT_VHOST=/
```

LLM provider keys are optional at boot, but generation and report flows need the provider used by the code path you run:

```bash
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
OPENAI_API_KEY=
XAI_API_KEY=
GROQ_API_KEY=
```

Background lesson generation and report analysis support `google`, `openai`, and `anthropic` providers. They default to Gemini and can be tuned independently:

```bash
LESSON_GENERATION_LLM_PROVIDER=google
LESSON_GENERATION_STRICT_MODEL=gemini-3.5-flash
LESSON_GENERATION_CREATIVE_MODEL=gemini-3.5-flash
LESSON_GENERATION_STRICT_TEMPERATURE=0.3
LESSON_GENERATION_CREATIVE_TEMPERATURE=0.8
LESSON_REPORT_LLM_PROVIDER=google
LESSON_REPORT_LLM_MODEL=gemini-3.5-flash
LESSON_REPORT_LLM_TEMPERATURE=0.3
```

The frontend dev server must be allowed by CORS:

```bash
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

## Architecture

The backend is organized around feature modules and shared infrastructure:

```text
backend/
|-- main.py                    # Uvicorn/Gunicorn entrypoint and Prometheus multiprocess setup
|-- config/                    # Pydantic settings
|-- config_celery/             # Celery application
|-- migrations/                # Alembic migration history
|-- src/
|   |-- auth/                  # JWT auth, passwords, auth views and dependencies
|   |-- users/                 # User profile models, schemas, services, repositories, UoW
|   |-- lessons/               # Lesson models, APIs, generation, completion, vocabulary, tasks
|   |-- lessons/agents/        # LLM lesson-generation workflow
|   |-- lessons/realtime_agents/ # LiveKit teacher agent, context, persistence, Piper TTS
|   |-- monitoring/            # Health endpoints for app, Redis, and RabbitMQ
|   |-- infrastructure/        # Database, Redis, and RabbitMQ adapters and lifespans
|   |-- common/                # Shared errors, pagination, schemas
|   `-- core/                  # FastAPI app factory, router, lifespan, middleware, logging
`-- tests/                     # Backend tests
```

Request handling follows the existing module pattern:

- `views.py` or `views/*_views.py` define FastAPI routes.
- `schemas.py` define request and response contracts.
- `services.py` or `services/*.py` hold business logic.
- `repository.py` and `uow.py` handle persistence boundaries.
- `models.py` define SQLAlchemy models loaded by Alembic autogeneration.

Keep new backend application code under `src/`, not at the repository root.

## Local Services

Start all backend dependencies:

```bash
make services-up
```

Stop them:

```bash
make services-down
```

RabbitMQ-only helpers are useful when PostgreSQL and Redis already run locally:

```bash
make rabbit-up
make rabbit-down
```

## Common Commands

```bash
make help               # Show backend Make targets
make install            # uv sync --locked
make dev                # Run FastAPI with reload
make run                # Run production-style Gunicorn entrypoint
make check              # Ruff format check, Ruff lint, Mypy, Pytest
make format             # Ruff format and safe autofixes
make lint               # Ruff lint and Mypy
make test               # Pytest with verbose output
make migrate            # Alembic upgrade head
make migration MSG=name # Generate an autogeneration migration
make init-lessons       # Seed technical lesson data
```

From the repository root, equivalent wrappers are available:

```bash
make dev-backend
make backend-check
make check
```

## Migrations

Apply all pending migrations:

```bash
make migrate
```

Create an autogeneration migration:

```bash
make migration MSG=add_feature
```

Create an empty manual migration:

```bash
make migration-empty MSG=manual_fix
```

Inspect or target migration state:

```bash
make migrations
make migration-current
make migrate-to REV=<revision>
make migrate-down REV=-1
```

Do not edit generated migration history casually. For schema changes, add a new Alembic migration and keep model changes and migration changes together.

## Background Jobs

Celery handles asynchronous backend work such as lesson report analysis. RabbitMQ must be running before workers start.

```bash
make rabbit-up
make celeryworker
```

For noisier local debugging:

```bash
make celeryworker-dev
```

Run Celery beat for periodic jobs when a flow requires scheduled execution:

```bash
make celerybeat
```

## Voice Lessons

Voice lessons use LiveKit for realtime rooms and a separate teacher-agent worker for lesson interaction.

For local development, install the `livekit-server` CLI and run a dev server:

```bash
make livekit-server
```

Use matching local credentials in `.env`:

```bash
LIVEKIT_URL=http://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
```

Run the teacher agent worker in another shell:

```bash
make run-voice-agent
```

For direct console testing against a lesson:

```bash
uv run python src/lessons/realtime_agents/teacher_agent.py console --user-id 1 --lesson-id 1
```

The realtime teacher agent currently supports the cascade pipeline, with provider choices intentionally limited to the implemented LiveKit plugins:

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

### Local Piper TTS

The realtime teacher agent uses cloud TTS by default. To use local Piper TTS, keep model files outside the repository and configure:

```bash
TTS_PROVIDER=piper
PIPER_MODEL_PATH=/absolute/path/to/en_US-lessac-medium.onnx
PIPER_CONFIG_PATH=/absolute/path/to/en_US-lessac-medium.onnx.json
PIPER_SAMPLE_RATE=22050
PIPER_SPEAKER_ID=
PIPER_LENGTH_SCALE=1.0
PIPER_VOLUME=1.0
PIPER_USE_CUDA=False
```

`PIPER_MODEL_PATH` is required when `TTS_PROVIDER=piper`. `PIPER_CONFIG_PATH` and `PIPER_SPEAKER_ID` are optional. Set `PIPER_SAMPLE_RATE` to match the selected voice model. The backend validates Piper output before passing audio to LiveKit.

Switch back to cloud TTS with:

```bash
TTS_PROVIDER=cloud
```

## Observability

The app prepares `PROMETHEUS_MULTIPROC_DIR` on startup for Prometheus multiprocess metrics.

To run the standalone local OpenTelemetry stack:

```bash
make otel
```

Grafana is exposed at `http://localhost:3000`. Stop the stack with:

```bash
make otel-down
```

If you use an OpenTelemetry collector, configure:

```bash
OPENTELEMETRY_ENDPOINT=http://localhost:4317
```

## Testing

Backend tests expect PostgreSQL, Redis, and RabbitMQ to be available unless an individual test is fully isolated.

```bash
make services-up
make check
```

For verbose test output:

```bash
make test
```

The CI-style backend check is:

```bash
make check
```

It runs Ruff format check, Ruff lint, Mypy, and Pytest.

## Troubleshooting

### `JWT_SECRET` validation fails at startup

Create `backend/.env` from `.env.example` and set `JWT_SECRET`. The setting is required by `config/settings.py`.

### API starts, but the frontend cannot call it

Check `CORS_ALLOWED_ORIGINS` in `backend/.env`. For Vite defaults it should include both `http://localhost:5173` and `http://127.0.0.1:5173`.

### PostgreSQL connection fails

Run `make services-up`, then confirm the database settings in `.env` match the Compose defaults. If the app starts but database queries fail, run `make migrate`.

### Redis or RabbitMQ health checks fail

Run `make services-up` for the full dependency stack or `make rabbit-up` when only RabbitMQ is missing. Confirm `REDIS_HOST=localhost` and `RABBIT_HOST=localhost` for the local Compose setup.

### Lesson generation does not finish

Check the relevant LLM provider key in `.env`, then inspect the API logs and Celery worker logs. Background report and generation flows need RabbitMQ and a running worker.

### Lesson report is missing after a voice lesson

Start RabbitMQ and a Celery worker:

```bash
make rabbit-up
make celeryworker
```

Then re-check the worker log for task failures.

### Voice session token is created, but the teacher does not join

Confirm `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` match the LiveKit server. Then start the teacher agent with `make run-voice-agent`.

### Piper mode fails immediately

Verify `PIPER_MODEL_PATH` points to an existing `.onnx` file outside the repository. If `PIPER_CONFIG_PATH` is set, it must also point to an existing file. Confirm the configured sample rate matches the model.

### `make check` fails on formatting

Run:

```bash
make format
make check
```

Review remaining Ruff, Mypy, or Pytest failures before committing.
