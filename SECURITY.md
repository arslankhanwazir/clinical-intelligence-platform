# Security Policy

NORTHSTAR has an implemented **synthetic-only M4 secure API foundation**, but the project is not approved for clinical use. No independent security certification, penetration test, regulatory clearance or clinical safety validation is claimed.

## Data handling

- Synthetic data only during development and evaluation.
- Never commit patient information, credentials, API keys, private keys, tokens or confidential third-party material.
- Keep local environment files and private datasets outside version control.
- Do not send secrets, patient information or confidential code to AI coding assistants or external services.
- The local SQLite database is development/test only; do not connect real patient systems.

## Reporting a vulnerability

Do not publish exploit details, patient information, credentials or sensitive logs in public issues. Until a dedicated security contact is published, report suspected issues privately to the project owner through an established private channel. Include the affected component, impact and safe reproduction steps; do not access or modify data that is not yours.

## Assurance status

M4 automated SQLite and restricted-role PostgreSQL CI checks and Gitleaks have passed. This is not an independent assessment or certification. Real Keycloak/MFA deployment, production secrets management, TLS/network controls, backups/restore, monitoring, independent security review and penetration testing remain open. No PHI processing, customer pilot or patient-care use is authorized.
