"""Post-restore disaster recovery verification runner for NORTHSTAR.

Validates the integrity of a restored database cluster:
1. Network connectivity and authenticated read access without credential leakage.
2. Alembic migration head and schema version validity.
3. PostgreSQL / SQLite foreign-key constraint validation.
4. Tenant isolation with restricted database roles (no SUPERUSER or BYPASSRLS bypass).
5. Full cryptographic SHA-256 audit ledger hash-chain continuity per tenant.
6. Evidence document SHA-256 digest match against stored metadata/manifests.

Crucial invariant: Skipped checks are never reported as passed.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Any

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.db.audit import verify_audit_chain
from app.db.models import AuditEvent, Tenant


def sanitize_connection_error(exc: Exception | str) -> str:
    """Strip database passwords and sensitive credentials from error messages."""
    msg = str(exc)
    msg = re.sub(r"://([^:@\s]+):([^@\s]+)@", r"://\1:***@", msg)
    msg = re.sub(r"password=([^\s;]+)", "password=***", msg, flags=re.IGNORECASE)
    return msg


def calculate_sha256(file_path: Path) -> str:
    """Calculate SHA-256 digest of a file in streaming 64KB chunks."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def verify_restored_database(
    database_url: str,
    evidence_dir: Path | None = None,
    tenant_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Verify an isolated restore without bypassing tenant row-level security.

    PostgreSQL tenant IDs must be supplied by the authorized site operator because
    a restricted role must not enumerate other tenants to perform verification.
    """
    start_time = time.perf_counter()
    checks: dict[str, bool | None] = {}
    details: dict[str, Any] = {}
    requested_tenant_ids = list(
        dict.fromkeys(tid.strip() for tid in (tenant_ids or []) if tid.strip())
    )
    verified_tenant_ids: list[str] = []

    # 1. Connection check with sanitized error reporting
    try:
        engine = create_engine(database_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database_connection"] = True
    except Exception as exc:
        checks["database_connection"] = False
        details["connection_error"] = sanitize_connection_error(exc)
        return {
            "status": "failed",
            "elapsed_seconds": round(time.perf_counter() - start_time, 3),
            "checks": checks,
            "details": details,
        }

    with Session(engine) as session:
        # 2. Schema / Alembic revision check
        try:
            revision = session.execute(text("SELECT version_num FROM alembic_version")).scalar()
            checks["schema_version_present"] = bool(revision)
            details["alembic_revision"] = revision
        except Exception as exc:
            if engine.dialect.name == "sqlite":
                # Local synthetic fixtures may use metadata.create_all without Alembic.
                try:
                    session.execute(text("SELECT count(*) FROM tenants")).scalar()
                    checks["schema_version_present"] = True
                    details["alembic_revision"] = "unversioned_test_schema"
                except Exception as sqlite_exc:
                    checks["schema_version_present"] = False
                    details["alembic_revision"] = "missing_tables"
                    details["schema_error"] = sanitize_connection_error(sqlite_exc)
            else:
                # PostgreSQL must expose its actual Alembic revision to the verifier.
                checks["schema_version_present"] = False
                details["alembic_revision"] = "unavailable"
                details["schema_error"] = sanitize_connection_error(exc)

        # 3. Foreign key integrity check (genuine validation across SQLite and PostgreSQL)
        try:
            if engine.dialect.name == "sqlite":
                fk_violations = session.execute(text("PRAGMA foreign_key_check")).fetchall()
                checks["foreign_key_integrity"] = len(fk_violations) == 0
                details["fk_violations"] = len(fk_violations)
            elif engine.dialect.name == "postgresql":
                # PostgreSQL tracks whether every FK constraint has been validated.
                # This covers single-column and composite constraints without rebuilding joins.
                fk_summary = session.execute(
                    text(
                        """
                        SELECT count(*) AS total_constraints,
                               count(*) FILTER (WHERE NOT convalidated) AS unvalidated_constraints
                        FROM pg_constraint
                        WHERE contype = 'f'
                          AND connamespace = 'public'::regnamespace
                        """
                    )
                ).one()
                total_constraints = int(fk_summary[0] or 0)
                unvalidated_constraints = int(fk_summary[1] or 0)
                checks["foreign_key_integrity"] = unvalidated_constraints == 0
                details["fk_constraints_checked"] = total_constraints
                details["fk_unvalidated_constraints"] = unvalidated_constraints
            else:
                checks["foreign_key_integrity"] = None
                details["fk_note"] = f"FK check skipped: unsupported dialect {engine.dialect.name}"
        except Exception as exc:
            checks["foreign_key_integrity"] = False
            details["fk_error"] = sanitize_connection_error(exc)

        # 4. Tenant records and RLS verification
        try:
            if engine.dialect.name != "postgresql":
                # Local SQLite fixtures can be enumerated, but cannot establish PostgreSQL RLS.
                local_tenants = session.scalars(select(Tenant)).all()
                verified_tenant_ids = [tenant.id for tenant in local_tenants]
                checks["tenant_records_exist"] = len(verified_tenant_ids) > 0
                details["tenant_count"] = len(verified_tenant_ids)
                checks["tenant_isolation_enforced"] = None
                details["tenant_isolation_note"] = (
                    "skipped: PostgreSQL RLS is not available on this dialect"
                )
            else:
                role_privs = session.execute(
                    text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
                ).fetchone()
                role_is_restricted = bool(
                    role_privs and not bool(role_privs[0]) and not bool(role_privs[1])
                )
                details["connecting_role_is_superuser"] = (
                    bool(role_privs[0]) if role_privs else None
                )
                details["connecting_role_bypasses_rls"] = (
                    bool(role_privs[1]) if role_privs else None
                )

                if not role_is_restricted:
                    checks["tenant_records_exist"] = False
                    checks["tenant_isolation_enforced"] = False
                    details["tenant_isolation_note"] = (
                        "failed: verification requires a non-superuser role without BYPASSRLS"
                    )
                elif not requested_tenant_ids:
                    # A restricted tenant-scoped role cannot discover all tenant IDs.
                    # Require an authorized operator to supply each tenant ID explicitly.
                    checks["tenant_records_exist"] = None
                    checks["tenant_isolation_enforced"] = None
                    details["tenant_verification"] = (
                        "incomplete: supply one or more --tenant-id values from the authorized site registry"
                    )
                else:
                    for tenant_id in requested_tenant_ids:
                        session.execute(
                            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                            {"tenant_id": tenant_id},
                        )
                        found_tenant = session.scalar(
                            select(Tenant.id).where(Tenant.id == tenant_id)
                        )
                        if found_tenant is not None:
                            verified_tenant_ids.append(tenant_id)

                    checks["tenant_records_exist"] = (
                        len(verified_tenant_ids) == len(requested_tenant_ids)
                        and len(verified_tenant_ids) > 0
                    )
                    details["tenant_count"] = len(verified_tenant_ids)
                    details["tenant_ids_supplied"] = len(requested_tenant_ids)

                    isolation_pair: tuple[str, str] | None = None
                    for visible_id in verified_tenant_ids:
                        session.execute(
                            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                            {"tenant_id": visible_id},
                        )
                        own_rows = (
                            session.execute(
                                text(
                                    "SELECT count(*) FROM audit_events WHERE tenant_id = :tenant_id"
                                ),
                                {"tenant_id": visible_id},
                            ).scalar()
                            or 0
                        )
                        if own_rows <= 0:
                            continue

                        for foreign_id in verified_tenant_ids:
                            if foreign_id == visible_id:
                                continue
                            session.execute(
                                text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                                {"tenant_id": foreign_id},
                            )
                            foreign_rows = (
                                session.execute(
                                    text(
                                        "SELECT count(*) FROM audit_events WHERE tenant_id = :tenant_id"
                                    ),
                                    {"tenant_id": foreign_id},
                                ).scalar()
                                or 0
                            )
                            if foreign_rows > 0:
                                isolation_pair = (visible_id, foreign_id)
                                break
                        if isolation_pair:
                            break

                    if isolation_pair is None:
                        checks["tenant_isolation_enforced"] = None
                        details["tenant_isolation_note"] = (
                            "skipped: two supplied tenants with existing audit rows are required "
                            "to exercise cross-tenant RLS"
                        )
                    else:
                        visible_id, foreign_id = isolation_pair
                        session.execute(
                            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                            {"tenant_id": visible_id},
                        )
                        leaked = (
                            session.execute(
                                text(
                                    "SELECT count(*) FROM audit_events WHERE tenant_id = :tenant_id"
                                ),
                                {"tenant_id": foreign_id},
                            ).scalar()
                            or 0
                        )
                        checks["tenant_isolation_enforced"] = leaked == 0
                        details["cross_tenant_leaked_rows"] = leaked
        except Exception as exc:
            checks["tenant_records_exist"] = False
            checks["tenant_isolation_enforced"] = False
            details["tenant_error"] = sanitize_connection_error(exc)

        # 5. Audit hash-chain continuity for explicitly authorized tenant scopes.
        try:
            if engine.dialect.name == "postgresql" and not verified_tenant_ids:
                checks["audit_hash_chain_valid"] = None
                details["audit_verification"] = (
                    "skipped: explicit tenant IDs are required for restricted PostgreSQL access"
                )
            else:
                audit_tenant_ids = (
                    verified_tenant_ids
                    if engine.dialect.name == "postgresql"
                    else [tenant.id for tenant in session.scalars(select(Tenant)).all()]
                )
                tenant_audit_statuses = {}
                all_audit_valid = True
                for tenant_id in audit_tenant_ids:
                    if engine.dialect.name == "postgresql":
                        session.execute(
                            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                            {"tenant_id": tenant_id},
                        )
                    events = session.scalars(
                        select(AuditEvent)
                        .where(AuditEvent.tenant_id == tenant_id)
                        .order_by(AuditEvent.occurred_at.asc(), AuditEvent.id.asc())
                    ).all()
                    valid = verify_audit_chain(list(events)) if events else True
                    tenant_audit_statuses[tenant_id] = {
                        "event_count": len(events),
                        "valid": valid,
                    }
                    if not valid:
                        all_audit_valid = False
                checks["audit_hash_chain_valid"] = all_audit_valid and bool(audit_tenant_ids)
                details["tenants_audit_status"] = tenant_audit_statuses
        except Exception as exc:
            checks["audit_hash_chain_valid"] = False
            details["audit_error"] = sanitize_connection_error(exc)

        # 6. Verify evidence PDF hashes from a manifest and immutable blob metadata.
        if evidence_dir is not None:
            if not evidence_dir.is_dir():
                checks["evidence_manifest_digest_match"] = False
                details["evidence_error"] = "Evidence directory is unavailable"
            else:
                try:
                    evidence_root = evidence_dir.resolve()
                    verified_count = 0
                    mismatches: list[str] = []
                    verification_performed = False

                    # A. Verify an exported file manifest when present.
                    manifest_file = evidence_root / "manifest.json"
                    if manifest_file.is_file():
                        verification_performed = True
                        with open(manifest_file, "r", encoding="utf-8") as mf:
                            manifest_data = json.load(mf)
                        checksums = manifest_data.get("checksums", {})
                        if not isinstance(checksums, dict) or not checksums:
                            mismatches.append("Evidence manifest contains no checksum entries")
                        else:
                            for relative_name, expected_hash in checksums.items():
                                relative_path = Path(str(relative_name))
                                if relative_path.is_absolute() or ".." in relative_path.parts:
                                    mismatches.append("Evidence manifest contains an unsafe path")
                                    continue
                                document_path = (evidence_root / relative_path).resolve()
                                try:
                                    document_path.relative_to(evidence_root)
                                except ValueError:
                                    mismatches.append(
                                        "Evidence manifest path escapes evidence storage"
                                    )
                                    continue
                                if not document_path.is_file():
                                    mismatches.append("Evidence manifest references a missing file")
                                    continue
                                if not isinstance(expected_hash, str) or len(expected_hash) != 64:
                                    mismatches.append(
                                        "Evidence manifest contains an invalid SHA-256 digest"
                                    )
                                    continue
                                if calculate_sha256(document_path).lower() != expected_hash.lower():
                                    mismatches.append("Evidence manifest digest mismatch")
                                else:
                                    verified_count += 1

                    # B. Verify immutable PDF blobs using the actual evidence blob table.
                    # PostgreSQL RLS requires explicit tenant scopes; SQLite can enumerate local fixtures.
                    blob_rows: list[Any] = []
                    if engine.dialect.name == "postgresql" and not verified_tenant_ids:
                        checks["evidence_manifest_digest_match"] = None
                        details["evidence_verification"] = (
                            "incomplete: explicit tenant IDs are required to inspect RLS-protected blobs"
                        )
                    else:
                        evidence_tenant_ids = (
                            verified_tenant_ids
                            if engine.dialect.name == "postgresql"
                            else [tenant.id for tenant in session.scalars(select(Tenant)).all()]
                        )
                        for tenant_id in evidence_tenant_ids:
                            if engine.dialect.name == "postgresql":
                                session.execute(
                                    text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                                    {"tenant_id": tenant_id},
                                )
                            blob_rows.extend(
                                session.execute(
                                    text(
                                        "SELECT storage_key, content_sha256 "
                                        "FROM evidence_document_blobs "
                                        "WHERE tenant_id = :tenant_id AND content_sha256 IS NOT NULL"
                                    ),
                                    {"tenant_id": tenant_id},
                                ).fetchall()
                            )

                    for row in blob_rows:
                        verification_performed = True
                        storage_key, expected_hash = str(row[0]), str(row[1])
                        relative_key = Path(storage_key)
                        if relative_key.is_absolute() or ".." in relative_key.parts:
                            mismatches.append("Evidence metadata contains an unsafe storage key")
                            continue
                        document_path = (evidence_root / relative_key).resolve()
                        try:
                            document_path.relative_to(evidence_root)
                        except ValueError:
                            mismatches.append("Evidence storage key escapes evidence directory")
                            continue
                        if not document_path.is_file():
                            mismatches.append("Evidence metadata references a missing PDF")
                            continue
                        if calculate_sha256(document_path).lower() != expected_hash.lower():
                            mismatches.append(
                                "Evidence document digest does not match stored metadata"
                            )
                        else:
                            verified_count += 1

                    if "evidence_manifest_digest_match" not in checks:
                        if verification_performed:
                            checks["evidence_manifest_digest_match"] = len(mismatches) == 0
                        else:
                            checks["evidence_manifest_digest_match"] = None
                            details["evidence_verification"] = (
                                "skipped: no manifest entries or stored evidence blobs were available"
                            )

                    details["evidence_verified_files"] = verified_count
                    if mismatches:
                        details["evidence_mismatches"] = mismatches
                except Exception as exc:
                    checks["evidence_manifest_digest_match"] = False
                    details["evidence_error"] = sanitize_connection_error(exc)
        else:
            # Crucial: a skipped evidence check makes the overall result incomplete.
            checks["evidence_manifest_digest_match"] = None
            details["evidence_verification"] = "skipped (no evidence directory provided)"

    elapsed = round(time.perf_counter() - start_time, 3)
    any_failed = any(value is False for value in checks.values())
    any_skipped = any(value is None for value in checks.values())
    if any_failed:
        overall_status = "failed"
    elif any_skipped:
        overall_status = "incomplete"
    else:
        overall_status = "passed"

    return {
        "status": overall_status,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed,
        "checks": checks,
        "details": details,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="NORTHSTAR Disaster Recovery Post-Restore Verifier"
    )
    parser.add_argument(
        "--database-url",
        default=os.environ.get("NORTHSTAR_RESTORE_DATABASE_URL"),
        help="Target isolated database URL (or NORTHSTAR_RESTORE_DATABASE_URL environment variable)",
    )
    parser.add_argument(
        "--evidence-dir", default=None, type=Path, help="Evidence storage directory"
    )
    parser.add_argument(
        "--tenant-id",
        action="append",
        default=[],
        help="Tenant ID from the authorized site registry; repeat once per tenant for PostgreSQL RLS checks",
    )
    args = parser.parse_args()
    if not args.database_url:
        parser.error("Provide --database-url or set NORTHSTAR_RESTORE_DATABASE_URL.")

    results = verify_restored_database(
        args.database_url,
        args.evidence_dir,
        tenant_ids=args.tenant_id,
    )
    print(json.dumps(results, indent=2))

    sys.exit(0 if results["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
