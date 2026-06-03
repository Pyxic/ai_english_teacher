# TODO

## Public Release Readiness

- Add screenshots, a short demo GIF, or a video that shows the main flow: onboarding, lesson generation, voice lesson, report, and vocabulary bank.
- Add CI badges to `README.md` after the GitHub repository and Actions workflow are public.
- Document the deployment story: API, frontend, worker, migrations, LiveKit, RabbitMQ, Redis, PostgreSQL, logs, and required production environment variables.
- Add a `Known Limitations` section to `README.md` that clearly marks experimental or incomplete areas.

## AI Workflow Hardening

- Add explicit retries, timeouts, and backoff for LLM and LiveKit provider calls.
- Add structured error handling for lesson generation failures, invalid model output, and provider outages.
- Add schema repair or retry-on-validation-failure for JSON output parsing in lesson generation.
- Add tests that cover malformed LLM responses, empty output, provider errors, and retry behavior.
- Add observability for AI workflows: request IDs, job IDs, provider names, model names, latency, and failure reasons.

## Realtime And Background Flow Verification

- Add integration or documented manual verification for the full voice lesson lifecycle.
- Add coverage for Celery report generation from lesson completion through persisted report state.
- Add tests for RabbitMQ/Celery unavailable scenarios where the API should fail gracefully or surface a useful status.
- Add documented commands for running local LiveKit, the teacher agent worker, and Celery together.

## Repository Quality

- Improve commit hygiene going forward with short, specific imperative subjects.
- Avoid generic commit subjects such as `refactoring`, `update CI`, or `add new features`.
- Keep generated output, IDE metadata, local observability dashboards, and local service overrides out of commits unless intentionally public.
- Close frontend warnings: Fast Refresh warnings in shared UI files and Vite large chunk warning.
- Add release notes or a changelog once the first public version is ready.

## Completed

- Replaced the old template-style `backend/README.md` with backend-specific setup, architecture, and troubleshooting notes.
- Added Gitleaks secret scanning to CI and ran a full-history scan before the first public push.
- Added Dependabot for backend `uv` and frontend npm dependency updates.
