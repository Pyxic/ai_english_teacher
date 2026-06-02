# Security Policy

## Supported Versions

The `main` branch is the supported development line. Security fixes should target `main` unless a maintained release branch exists.

## Reporting a Vulnerability

Do not report security vulnerabilities through public issues.

Use GitHub private vulnerability reporting if it is enabled for the repository. If it is not available, contact the maintainer privately through their GitHub profile before sharing technical details publicly.

Please include:

- affected component or endpoint
- reproduction steps
- expected and actual impact
- relevant logs or proof of concept, with secrets removed

## Secret Handling

Never commit real `.env` files, API keys, JWT secrets, LiveKit credentials, local model files, database dumps, or production logs. Use `backend/.env.example` and `frontend/.env.example` for safe configuration examples.

Rotate any credential that may have been committed, logged, pasted into an issue, or exposed through CI output.
