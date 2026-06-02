# Contributing

Thanks for taking the time to improve AI English Teacher. Keep changes focused, tested, and aligned with the existing backend/frontend structure.

## Development Setup

Install all dependencies from the repository root:

```bash
make install
```

Create local environment files:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Start backend services when working on API, persistence, Celery, or agent code:

```bash
cd backend && make services-up
```

## Checks

Run the relevant checks before opening a pull request:

```bash
make backend-check
make frontend-check
```

Use `make check` for the full repository check. Install pre-commit hooks with:

```bash
make pre-commit-install
```

## Code Style

Backend code uses Ruff formatting, Ruff linting, and strict Mypy. Keep application code under `backend/src`, tests under `backend/tests`, and migrations under `backend/src/infrastructure/database/migrations`.

Frontend code uses React, TypeScript, Tailwind CSS, and shadcn-compatible primitives. Prefer existing components in `frontend/src/components/ui` before adding new base UI.

## Tests

Add focused tests for behavior changes:

- Backend: `backend/tests/test_*.py`
- Frontend: `*.test.ts` or `*.test.tsx`

For database schema changes, add an Alembic migration instead of editing migration history.

## Commits and Pull Requests

Use short imperative commit subjects, for example `add profile validation` or `fix lesson report state`.

Pull requests should include:

- affected area (`backend`, `frontend`, `docs`, or `infra`)
- user-visible behavior change
- test results
- linked issue or OpenSpec change when relevant
- screenshots or screen recordings for UI changes

Do not commit `.env` files, local model files, generated build output, caches, or IDE/agent workspace metadata.
