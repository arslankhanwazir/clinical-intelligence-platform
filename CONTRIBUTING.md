# Contributing to NORTHSTAR

NORTHSTAR is an independent clinical-intelligence project. On 28 November 2026 the owner explicitly authorized temporary public repository visibility so the connected assistant can inspect and propose changes. This is an inspection exception, not a declaration that the project is open source or approved for unrestricted external contribution. Contributions must preserve its security, privacy, clean-room and clinical-safety boundaries.

## Current repository policy
- Repository visibility is temporarily Public at the owner's direction for assistant inspection (2026-11-28). This is not permanent-publication or open-source approval; the owner will decide separately whether to restore Private or approve public release.
- No `LICENSE` file is present. Public visibility does not grant permission to reuse project code, documents, designs or assets. Do not accept outside contributions or advertise the project as open source during this temporary period.
- The `main` branch currently has no server-enforced protection (`protected=false` in the GitHub branch response checked 2026-11-28). Until protection is configured, follow the manual branch/PR policy below.
- Do not commit directly to `main`. Create a short-lived feature branch for each change.
- Keep the temporary public repository free of real patient data, secrets, private operational details and confidential third-party material; run Gitleaks and review every public-facing diff.
- Review the complete diff and run the relevant checks before merging.
- Use a pull request for every change where GitHub permits it; the sole maintainer must review their own change before merging and record that limitation. Add an independent reviewer before accepting external contributions.
- Never force-push to `main`, rewrite shared history, or delete the default branch.

## Data and security
- Synthetic data only during prototype development. Do not commit real patient data, PHI, credentials, tokens, private keys or secrets.
- Run the configured Gitleaks workflow and resolve findings before merging.
- Report suspected vulnerabilities privately; do not publish exploit details or sensitive data in public issues.

## Clean-room and licensing
- Contribute only material you are authorized to use and that has a reviewed licence or clear ownership basis.
- Do not submit confidential third-party or former-employer code, prompts, documents, datasets, customer information, trade secrets or protected UI.
- Record dependency, model, dataset and asset name, source, version and licence before adoption.
- Obtain appropriate written contributor/IP terms before accepting substantive external contributions.

## Change quality
- Keep changes small and focused; document material architecture, security, model, evidence and clinical-scope changes.
- Add or update tests for implemented behaviour. Do not describe unimplemented controls as operational.
- Do not introduce clinical rules, diagnosis, treatment recommendations or live patient workflows without the required clinical and regulatory approvals.
