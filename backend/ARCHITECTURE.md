# Architecture Guide

## Goal
Keep code feature-first, predictable, and easy to extend.

## Top-Level Structure

```text
backend/
  app/                # App assembly/composition root (entrypoints, global router wiring)
  apps/               # Domain applications (feature modules)
  infrastructure/     # Technical adapters (db session, redis, rabbit, etc.)
  common/             # Shared primitives (base schemas, pagination, common errors)
```

Current project already uses:
- `backend/apps/dummy/*` as a reference app module.
- `backend/presentation/*` as transport layer assembly.

## App Module Contract (`backend/apps/<domain>`)

Each domain module should contain:

- `api.py` — FastAPI endpoints for this domain only.
- `schemas.py` — request/response DTOs.
- `service.py` — business use-cases.
- `repository.py` — repository contracts + implementations.
- `models.py` — SQLAlchemy models for this domain.
- `uow.py` — unit-of-work contract/implementation.
- `dependencies.py` — DI factories for this domain.

## Dependency Rules

Allowed direction:

1. `api -> service -> repository -> models`
2. `service -> uow`
3. `dependencies -> infrastructure/db session`

Not allowed:

1. `api` writing SQL directly.
2. `service` importing FastAPI.
3. Cross-domain direct repository access without explicit integration layer.

## How To Add New Domain (`orders`, `users`, etc.)

1. Create `backend/apps/<domain>/` with the same file set as `dummy`.
2. Add router include in `backend/presentation/api/router.py`.
3. Add SQLAlchemy model(s) in `<domain>/models.py`.
4. Ensure model is imported by model loader (`backend.db.models.load_all_models` scans `backend.apps.*.models`).
5. Add tests for:
   - API endpoint behavior
   - service use-cases
   - repository integration

## Transitional Notes

- Legacy paths should not be used for new code.
- New domain work must be created under `backend/apps/*`.
