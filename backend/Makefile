SHELL := /bin/bash

UV := uv
PYTEST := $(UV) run pytest
ALEMBIC := $(UV) run alembic

MSG ?= new_migration
REV ?= -1

.PHONY: help
help: ## Show available commands
	@grep -E '^[a-zA-Z0-9_.-]+:.*?## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-22s\033[0m %s\n", $$1, $$2}'

.PHONY: install
install: ## Install dependencies from lock file
	$(UV) sync --locked

.PHONY: run
run: ## Run app (production mode from settings)
	$(UV) run python main.py

.PHONY: dev
dev: ## Run app with autoreload
	RELOAD=True $(UV) run python main.py

.PHONY: test
test: ## Run all tests
	$(PYTEST) -vv .

.PHONY: lint
lint: ## Run linters (ruff + mypy)
	$(UV) run ruff check --output-format=concise .
	$(UV) run mypy .

.PHONY: format
format: ## Auto-format code with ruff and apply safe autofixes without failing on remaining lint issues
	$(UV) run ruff check --fix --exit-zero --output-format=concise .
	$(UV) run ruff format .

.PHONY: check
check: ## Run format check + lint + tests
	$(UV) run ruff format --check .
	$(UV) run ruff check --output-format=concise .
	$(UV) run mypy .
	$(PYTEST) -q

.PHONY: migrate
migrate: ## Apply all migrations (upgrade head)
	$(ALEMBIC) upgrade head

.PHONY: migrate-down
migrate-down: ## Revert migrations (default REV=-1)
	$(ALEMBIC) downgrade $(REV)

.PHONY: migrate-to
migrate-to: ## Upgrade/downgrade to specific revision (use: make migrate-to REV=<revision>)
	$(ALEMBIC) upgrade $(REV)

.PHONY: migration
migration: ## Create autogenerate migration (use: make migration MSG=add_users)
	$(ALEMBIC) revision --autogenerate -m "$(MSG)"

.PHONY: migration-empty
migration-empty: ## Create empty migration (use: make migration-empty MSG=manual_fix)
	$(ALEMBIC) revision -m "$(MSG)"

.PHONY: migrations
migrations: ## Show migration history
	$(ALEMBIC) history

.PHONY: migration-current
migration-current: ## Show current migration revision
	$(ALEMBIC) current

.PHONY: init-lessons
init-lessons: ## Initialize technical lesson data
	$(UV) run python -m src.lessons.init_script

.PHONY: celeryworker
celeryworker: ## Run Celery worker for background tasks
	PYTHONPATH=$(PWD) $(UV) run celery -A config_celery.app worker --loglevel=INFO

.PHONY: celeryworker-dev
celeryworker-dev: ## Run Celery worker with DEBUG logging
	PYTHONPATH=$(PWD) $(UV) run celery -A config_celery.app worker --loglevel=DEBUG

.PHONY: celerybeat
celerybeat: ## Run Celery beat scheduler for periodic tasks
	PYTHONPATH=$(PWD) $(UV) run celery -A config_celery.app beat --loglevel=INFO

.PHONY: services-up
services-up: ## Start local dependencies (db, redis, rabbitmq)
	docker compose up -d --wait db redis rmq

.PHONY: rabbit-up
rabbit-up: ## Start only local RabbitMQ
	docker compose up -d --wait rmq

.PHONY: rabbit-down
rabbit-down: ## Stop only local RabbitMQ
	docker compose stop rmq

.PHONY: services-down
services-down: ## Stop local dependencies
	docker compose down

.PHONY: otel
otel: ## Start standalone OpenTelemetry stack (Grafana + Tempo + Prometheus) at http://localhost:3000
	docker start otel-lgtm 2>/dev/null || docker run -d --name otel-lgtm \
		-p 3000:3000 -p 4317:4317 -p 4318:4318 \
		-v $(PWD)/deploy/prometheus.yaml:/otel-lgtm/prometheus.yaml \
		-v $(PWD)/deploy/grafana/dashboards:/var/lib/grafana/dashboards \
		-v $(PWD)/deploy/grafana/provisioning/dashboards/backend.yaml:/otel-lgtm/grafana/conf/provisioning/dashboards/backend.yaml \
		grafana/otel-lgtm

.PHONY: otel-down
otel-down: ## Stop the standalone OpenTelemetry stack
	docker stop otel-lgtm

.PHONY: run-voice-agent
run-voice-agent: ## Run the LiveKit realtime teacher agent worker
	$(UV) run python -m src.lessons.realtime_agents.teacher_agent start

.PHONY: livekit-server
livekit-server: ## Run a local LiveKit server in dev mode
	livekit-server --dev
