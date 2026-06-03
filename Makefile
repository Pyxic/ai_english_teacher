SHELL := /bin/bash

.PHONY: help
help: ## Show available commands
	@grep -E '^[a-zA-Z0-9_.-]+:.*?## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-24s\033[0m %s\n", $$1, $$2}'

.PHONY: install
install: ## Install backend and frontend dependencies
	cd backend && make install
	cd frontend && npm ci

.PHONY: dev-backend
dev-backend: ## Run backend with autoreload
	cd backend && make dev

.PHONY: dev-frontend
dev-frontend: ## Run frontend Vite dev server
	cd frontend && npm run dev

.PHONY: backend-check
backend-check: ## Run backend format check, lint, typecheck, and tests
	cd backend && make check

.PHONY: frontend-check
frontend-check: ## Run frontend lint, tests, and build
	cd frontend && npm run lint
	cd frontend && npm run test
	cd frontend && npm run build

.PHONY: check
check: backend-check frontend-check ## Run all repository checks

.PHONY: secret-scan
secret-scan: ## Run a full-history Gitleaks scan before public push
	@if command -v gitleaks >/dev/null 2>&1; then \
		gitleaks git --redact --verbose --log-opts="--all"; \
	else \
		docker run --rm -v "$(CURDIR):/repo" ghcr.io/gitleaks/gitleaks:v8.30.1 git --redact --verbose --log-opts="--all" /repo; \
	fi

.PHONY: pre-commit-install
pre-commit-install: ## Install root pre-commit hooks
	cd backend && uv run pre-commit install -c ../.pre-commit-config.yaml

.PHONY: pre-commit
pre-commit: ## Run all pre-commit hooks
	cd backend && uv run pre-commit run -c ../.pre-commit-config.yaml --all-files
