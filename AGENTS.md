# Repository Guidelines

## Project Overview

This repository contains an AI English teacher application with a FastAPI backend, a Vite/React frontend, documentation, and OpenSpec change artifacts.

## Global Setup & Commands

- `cd backend && make install`: install Python dependencies from `uv.lock`.
- `cd backend && make services-up`: start local PostgreSQL, Redis, and RabbitMQ services.
- `cd backend && make dev`: run the FastAPI app with reload enabled.
- `cd backend && make check`: run Ruff format check, Ruff lint, Mypy, and Pytest.
- `cd backend && make migration MSG=add_feature`: create an Alembic autogeneration migration.
- `cd frontend && npm install`: install frontend dependencies from `package-lock.json`.
- `cd frontend && npm run dev`: start the Vite dev server.
- `cd frontend && npm run build`: run TypeScript build checks and produce a Vite build.
- `cd frontend && npm run lint`: run ESLint.
- `cd frontend && npm run test`: run Vitest tests.

## Global Code Style

Backend code uses Python 3.12+ with strict Mypy settings and Ruff formatting at 120 columns. Keep application code under `backend/src`, configuration under `backend/config`, and tests under `backend/tests`. Use async SQLAlchemy patterns already present in repositories, services, and unit-of-work modules.

Frontend code uses TypeScript, React 18, Vite, Tailwind CSS, and shadcn/ui-style primitives. Keep reusable UI in `frontend/src/components/ui`, route pages in `frontend/src/pages`, API access in `frontend/src/services`, and hooks as `use*.ts`. Prefer the `@/*` path alias for frontend imports.

Tests follow the existing `test_*.py`, `*.test.ts`, and `*.test.tsx` naming patterns. Add focused tests beside the behavior being changed.

## Repository Quirks

The repository root is the Git root; backend history is preserved under `backend/`. Recent commit subjects are short, imperative-style summaries such as `add authorization`, `add onboarding`, and `refactoring`. For pull requests, include the affected area, the user-visible change, test results, and screenshots for frontend UI changes.

OpenSpec material lives in `openspec/changes` and `openspec/specs`; keep implementation aligned with active change documents when one exists. Backend environment variables are read without a prefix; local secrets belong in `.env` files, not source.

## Anti-Patterns (NEVER do these)

- Do not bypass backend `make check` or frontend lint/test commands after touching shared behavior.
- Do not hand-roll new frontend base components when an existing shadcn-compatible primitive fits.
- Do not edit generated Alembic migration history casually; add a new migration for schema changes.
- Do not commit local `.env`, model files, voice assets, build output, or cache directories.
