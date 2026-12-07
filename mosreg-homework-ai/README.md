# MOSREG HOMEWORK AI

A small, read-only bridge between ChatGPT and the student's own Mosreg school account.

## What is included

- `SKILL.md`: assistant workflow and safety rules.
- `connector/`: FastAPI service with read-only homework list/detail routes.
- `openapi.yaml`: schema to register the deployed connector as a ChatGPT Action/API tool.
- Docker setup and environment template.

## Important: upstream API is not yet verified

The Mosreg portal's exact homework API routes and response schema must be confirmed from official documentation or the user's own authenticated browser session. This repository intentionally does not guess those routes. The example paths in `.env.example` are placeholders and will not work until replaced with verified paths.

The current bridge assumes the school API accepts a Bearer token. If the official client uses a different supported authentication mechanism, the connector must be adapted without placing credentials in source code or chat.

## Run locally

1. Copy `.env.example` to `.env`.
2. Set `MOSREG_API_BASE_URL`, `MOSREG_API_TOKEN`, and the verified homework paths.
3. Install dependencies: `pip install -r requirements.txt`.
4. Run: `uvicorn connector.main:app --host 127.0.0.1 --port 8000`.
5. Check `GET /health`.

Do not expose this service directly to the public internet without HTTPS, authentication in front of the connector, rate limiting, and appropriate access controls. The school token must be stored only in the server's secret environment, never in GitHub.

## Connect to ChatGPT

Deploy the service to a trusted HTTPS host, then replace the placeholder server URL in `openapi.yaml` with the deployed origin. Import the schema into a ChatGPT Action or another supported API-connection mechanism available in the account. The user must complete any required authorization/connection steps in ChatGPT. A Skill markdown file by itself does not register a live API connection.

## Current limitations

- Homework list/detail only.
- No attachment download until the official attachment route and its access rules are verified.
- No automatic answer submission or account modification.
- No automatic login, CAPTCHA/MFA bypass, or token refresh.
