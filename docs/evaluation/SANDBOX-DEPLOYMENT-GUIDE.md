# Sandbox deployment guide (synthetic data only)

Goal: a hosted, read-only evaluation copy of the web app and API. Evaluators sign in with sandbox accounts. No source code is deployed to evaluator machines.

## Host
- Linux server you control, Ubuntu 24.04, 4 GB RAM minimum, not shared with production.
- PostgreSQL 16, Python 3.13 virtual environment, Node.js 20+, a reverse proxy with HTTPS.

## Steps
1. Create a database and role. Run migrations: `alembic upgrade head` from `services/api`.
2. Load synthetic data only. Do not load any real patient record.
3. Configure the API with `APP_ENV=development`, the database URL, and the identity provider settings. Do not use test mappers (see the security record).
4. Build the web app: `npm ci && npm run build` in `web`. Serve it behind HTTPS.
5. Set rate limits, and enable access logging at the proxy.
6. Create one sandbox account per evaluator. Share credentials privately.
7. Put a banner on every page: "Synthetic demonstration. Not for clinical use."

## Before any evaluator is given access
- Signed evaluator access terms (see EVALUATOR-ACCESS-TERMS-DRAFT.md).
- A written test scope, if security testing is permitted.
- Confirmed backups and the ability to take the sandbox down.

## Not done by this guide
- Real two-factor sign-in on the sandbox identity provider. Until it is configured, sandbox sign-in is for demonstration only.
