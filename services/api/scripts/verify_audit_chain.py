"""CLI utility to verify cryptographic SHA-256 audit chain continuity without superuser privileges."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.audit.verifier import verify_all_tenants_audit_ledgers, verify_tenant_audit_ledger
from app.core.config import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant-id", default=None, help="Specific tenant ID to verify (optional)")
    parser.add_argument("--database-url", default=None, help="Database URL override")
    args = parser.parse_args()

    settings = get_settings()
    db_url = args.database_url or settings.database_url.get_secret_value()
    engine = create_engine(db_url)

    with Session(engine) as session:
        if args.tenant_id:
            res = verify_tenant_audit_ledger(session, args.tenant_id)
            report = {
                "verified_at": datetime.now(timezone.utc).isoformat(),
                "status": "passed" if res.is_valid else "failed",
                "tenant_id": res.tenant_id,
                "total_events": res.total_events,
                "broken_sequence_id": res.broken_sequence_id,
            }
        elif engine.dialect.name == "postgresql":
            role_privs = session.execute(
                __import__("sqlalchemy").text(
                    "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
                )
            ).fetchone()
            is_restricted = bool(
                role_privs and not bool(role_privs[0]) and not bool(role_privs[1])
            )
            if is_restricted:
                report = {
                    "verified_at": datetime.now(timezone.utc).isoformat(),
                    "status": "incomplete",
                    "reason": (
                        "A tenant-scoped database role cannot enumerate other tenants. "
                        "Supply --tenant-id from the authorized site registry."
                    ),
                }
            else:
                report = verify_all_tenants_audit_ledgers(session)
                report["verified_at"] = datetime.now(timezone.utc).isoformat()
        else:
            report = verify_all_tenants_audit_ledgers(session)
            report["verified_at"] = datetime.now(timezone.utc).isoformat()

    print(json.dumps(report, indent=2))
    sys.exit(0 if report["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
