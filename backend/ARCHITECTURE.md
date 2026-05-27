# Architecture Guide

## Goal
Keep code feature-first, predictable, and easy to extend.

## Top-Level Structure

```text
backend/
  src/core/           # App assembly/composition root (entrypoints, global router wiring)
  src/<domain>/       # Domain applications (feature modules)
  src/infrastructure/ # Technical adapters (db session, redis, rabbit, etc.)
  src/common/         # Shared primitives (base schemas, pagination, common errors)
```

Current project already uses:
- `backend/src/<domain>/*` for feature-first domain modules.
- `backend/src/core/*` as transport/application assembly.

## App Module Contract (`backend/src/<domain>`)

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

1. Create `backend/src/<domain>/` with the module files needed by that domain.
2. Add router include in `backend/src/core/router.py`.
3. Add SQLAlchemy model(s) in `<domain>/models.py`.
4. Ensure model is imported by model loader (`src.infrastructure.database.model_loader.load_all_models` scans top-level `src` domain packages).
5. Add tests for:
   - API endpoint behavior
   - service use-cases
   - repository integration

## Transitional Notes

- Legacy paths should not be used for new code.
- New domain work must be created under `backend/src/*`.
