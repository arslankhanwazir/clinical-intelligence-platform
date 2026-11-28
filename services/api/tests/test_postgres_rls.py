import pytest
from uuid import uuid4
from sqlalchemy import select, text

from app.db.models import Tenant
from app.patient_context.models import ImportBatch
from app.db.session import SessionLocal, engine
from conftest import admin_session, tenant_scoped_session


@pytest.mark.skipif(engine.dialect.name != "postgresql", reason="PostgreSQL RLS integration test")
def test_application_database_role_is_not_superuser_or_bypassrls():
    db = SessionLocal()
    try:
        is_superuser, bypass_rls = db.execute(
            text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        ).one()
        assert is_superuser is False
        assert bypass_rls is False
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL privilege integration test"
)
def test_application_role_has_no_audit_update_or_delete_privilege():
    db = SessionLocal()
    try:
        can_update, can_delete = db.execute(
            text(
                "SELECT has_table_privilege(current_user, 'audit_events', 'UPDATE'), "
                "has_table_privilege(current_user, 'audit_events', 'DELETE')"
            )
        ).one()
        assert can_update is False
        assert can_delete is False
    finally:
        db.close()


@pytest.mark.skipif(engine.dialect.name != "postgresql", reason="PostgreSQL RLS integration test")
def test_postgres_rls_hides_rows_from_other_tenants(tenant_id, other_tenant_id):
    db = tenant_scoped_session(tenant_id)
    try:
        visible_ids = set(db.scalars(select(Tenant.id)).all())
        assert visible_ids == {tenant_id}
        hidden = db.scalar(select(Tenant.id).where(Tenant.id == other_tenant_id))
        assert hidden is None
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M5 RLS integration test"
)
def test_all_m5_tables_have_forced_row_level_security():
    tables = [
        "import_batches",
        "source_records",
        "patients",
        "encounters",
        "observations",
        "medications",
        "medication_statements",
        "allergy_intolerances",
        "conditions",
        "patient_access_grants",
        "data_quality_flags",
        "source_freshness_policies",
    ]
    db = SessionLocal()
    try:
        for table in tables:
            enabled, forced = db.execute(
                text(
                    "SELECT relrowsecurity, relforcerowsecurity "
                    "FROM pg_class WHERE relname = :table_name"
                ),
                {"table_name": table},
            ).one()
            assert enabled is True, table
            assert forced is True, table
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M5 RLS integration test"
)
def test_m5_import_batch_rows_are_isolated_by_tenant(tenant_id, other_tenant_id):
    db = admin_session()
    try:
        for current_tenant in (tenant_id, other_tenant_id):
            db.add(
                ImportBatch(
                    id=str(uuid4()),
                    tenant_id=current_tenant,
                    site_id=None,
                    actor_sub="synthetic-test",
                    source_system="synthetic-rls-test",
                    import_format="json",
                    schema_version="1.0",
                    transform_version="m5-test",
                    idempotency_key=f"rls-{current_tenant}",
                    payload_sha256="a" * 64,
                    status="completed",
                    accepted_count=0,
                    duplicate_count=0,
                    rejected_count=0,
                    correlation_id="rls-test",
                )
            )
        db.commit()
    finally:
        db.close()

    scoped = tenant_scoped_session(tenant_id)
    try:
        visible = scoped.scalars(
            select(ImportBatch.tenant_id).where(ImportBatch.source_system == "synthetic-rls-test")
        ).all()
        assert visible == [tenant_id]
    finally:
        scoped.close()
