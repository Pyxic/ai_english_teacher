# backend

This project was generated using fastapi_template.

## UV

This project uses uv. It's a modern dependency management
tool.

To run the project use this set of commands:

```bash
uv sync --locked
uv run -m backend
```

This will start the server on the configured host.

You can find swagger documentation at `/api/docs`.

You can read more about uv here: https://docs.astral.sh/ruff/

## Docker

You can start the project with docker using this command:

```bash
docker compose up --build
```

This command exposes the web application on port 8000, mounts current directory and enables autoreload.

But you have to rebuild image every time you modify `uv.lock` or `pyproject.toml` with this command:

```bash
docker compose build
```

## Project structure

```bash
$ tree "backend"
backend
├── __main__.py  # Startup script.
├── apps  # Feature-first domain modules.
│   └── dummy
│       ├── api.py  # Endpoints for dummy domain.
│       ├── service.py  # Business use-cases.
│       ├── repository.py  # Repository contract and implementation.
│       ├── models.py  # SQLAlchemy models for domain.
│       ├── schemas.py  # Pydantic request/response DTOs.
│       └── uow.py  # Unit of work for domain transaction scope.
├── config  # Application settings/configuration.
├── db
│   ├── migrations  # Alembic migrations.
│   └── repositories  # Reusable infrastructure repositories.
├── presentation  # Transport/API assembly.
│   ├── app.py  # FastAPI app factory.
│   ├── lifespan.py
│   └── api/router.py  # Main API router wiring.
└── services  # External service integrations (redis/rabbit).
```

## Configuration

This application can be configured with environment variables.

You can create `.env` file in the root directory and place all
environment variables here. 

Environment variables are read without any prefix.

For example if you see in your settings a variable named like
`random_parameter`, you should provide the `RANDOM_PARAMETER`
variable to configure the value.

An example of .env file:
```bash
RELOAD="True"
PORT="8000"
ENVIRONMENT="dev"
```

You can read more about BaseSettings class here: https://pydantic-docs.helpmanual.io/usage/settings/
## OpenTelemetry 

If you want to start your project with OpenTelemetry collector 
you can add `-f ./deploy/docker-compose.otlp.yml` to your docker command.

Like this:

```bash
docker compose -f docker-compose.yml -f deploy/docker-compose.otlp.yml --project-directory . up
```

This command will start grafana with full opentelemetry stack at http://localhost:3000/. 
After sending a requests you can see traces at explore tab in drilldown.

This docker configuration is not supposed to be used in production. 
It's only for demo purpose.

You can read more about OpenTelemetry here: https://opentelemetry.io/

## Pre-commit

To install pre-commit simply run inside the shell:
```bash
pre-commit install
```

pre-commit is very useful to check your code before publishing it.
It's configured using .pre-commit-config.yaml file.

By default it runs:
* mypy (validates types);
* ruff (spots possible bugs);


You can read more about pre-commit here: https://pre-commit.com/

## Migrations

If you want to migrate your database, you should run following commands:
```bash
# To run all migrations until the migration with revision_id.
alembic upgrade "<revision_id>"

# To perform all pending migrations.
alembic upgrade "head"
```

### Reverting migrations

If you want to revert migrations, you should run:
```bash
# revert all migrations up to: revision_id.
alembic downgrade <revision_id>

# Revert everything.
 alembic downgrade base
```

### Migration generation

To generate migrations you should run:
```bash
# For automatic change detection.
alembic revision --autogenerate

# For empty file generation.
alembic revision
```

## Init scripts

To initialize technical lesson data, run:

```bash
make init-lessons
```

This command is idempotent and seeds missing grammar concepts from `src/lessons/seed_data.py`.

## Local Piper TTS

The realtime English teacher agent uses cloud TTS by default. To run it with local Piper TTS, install or download a Piper voice model outside the repository and point the backend settings at the model files.

Required file:

- `*.onnx` Piper voice model, for example `en_US-lessac-medium.onnx`

Optional file:

- `*.onnx.json` voice config file, usually shipped beside the model

Environment variables:

```bash
TTS_PROVIDER="piper"
PIPER_MODEL_PATH="/absolute/path/to/en_US-lessac-medium.onnx"
PIPER_CONFIG_PATH="/absolute/path/to/en_US-lessac-medium.onnx.json"
PIPER_SAMPLE_RATE="22050"
PIPER_SPEAKER_ID=""
PIPER_LENGTH_SCALE="1.0"
PIPER_VOLUME="1.0"
PIPER_USE_CUDA="False"
```

`PIPER_MODEL_PATH` is required when `TTS_PROVIDER=piper`. `PIPER_CONFIG_PATH` and `PIPER_SPEAKER_ID` are optional. Set `PIPER_SAMPLE_RATE` to the sample rate of the selected voice model; the plugin validates Piper output before passing audio to LiveKit.

To switch back to cloud TTS, remove `TTS_PROVIDER` or set:

```bash
TTS_PROVIDER="cloud"
```

Then run the worker as usual. For local console runs that target a lesson:

```bash
uv run python src/lessons/realtime_agents/teacher_agent.py console --user-id 1 --lesson-id 1
```


## Running tests

If you want to run it in docker, simply run:

```bash
docker compose run --build --rm api pytest -vv .
docker compose down
```

For running tests on your local machine.
1. you need to start all aux services.

We can do so by using our `docker-compose.yaml` configuration. It already has everything we need.

```bash
docker compose up -d --wait db redis rmq
```

2. Run tests.
```bash
pytest -vv .
```
