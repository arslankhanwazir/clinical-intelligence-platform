from __future__ import annotations

from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.audit.verifier import verify_all_tenants_audit_ledgers, verify_tenant_audit_ledger
from app.db.audit import append_audit_event
from app.db.models import Base, Tenant


def _setup_test_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine


def test_audit_verifier_passes_on_valid_chain():
    engine = _setup_test_db()
    tenant_id = f"tenant_{uuid4().hex[:8]}"

    with Session(engine) as session:
        session.add(Tenant(id=tenant_id, name="Test Tenant"))
        session.flush()

        for i in range(5):
            append_audit_event(
                session,
                tenant_id=tenant_id,
                actor_sub="user_1",
                action=f"action_{i}",
                resource_type="document",
                resource_id=f"doc_{i}",
                outcome="success",
                correlation_id=str(uuid4()),
            )
        session.commit()

        result = verify_tenant_audit_ledger(session, tenant_id)
        assert result.is_valid is True
        assert result.total_events == 5
        assert result.broken_sequence_id is None

        all_result = verify_all_tenants_audit_ledgers(session)
        assert all_result["status"] == "passed"
        assert all_result["total_events_verified"] == 5


def test_audit_verifier_detects_tampered_payload():
    engine = _setup_test_db()
    tenant_id = f"tenant_{uuid4().hex[:8]}"

    with Session(engine) as session:
        session.add(Tenant(id=tenant_id, name="Test Tenant"))
        session.flush()

        event1 = append_audit_event(
            session,
            tenant_id=tenant_id,
            actor_sub="user_1",
            action="action_1",
            resource_type="doc",
            resource_id="1",
            outcome="success",
            correlation_id=str(uuid4()),
        )
        append_audit_event(
            session,
            tenant_id=tenant_id,
            actor_sub="user_1",
            action="action_2",
            resource_type="doc",
            resource_id="2",
            outcome="success",
            correlation_id=str(uuid4()),
        )
        session.commit()

        # Maliciously modify event1 action directly without updating hash
        event1.action = "tampered_action"
        session.commit()

        result = verify_tenant_audit_ledger(session, tenant_id)
        assert result.is_valid is False
        assert result.total_events == 2
        assert result.broken_sequence_id == event1.id


def test_audit_verifier_detects_missing_intermediate_event():
    engine = _setup_test_db()
    tenant_id = f"tenant_{uuid4().hex[:8]}"

    with Session(engine) as session:
        session.add(Tenant(id=tenant_id, name="Test Tenant"))
        session.flush()

        append_audit_event(
            session,
            tenant_id=tenant_id,
            actor_sub="user_1",
            action="action_1",
            resource_type="doc",
            resource_id="1",
            outcome="success",
            correlation_id=str(uuid4()),
        )
        event2 = append_audit_event(
            session,
            tenant_id=tenant_id,
            actor_sub="user_1",
            action="action_2",
            resource_type="doc",
            resource_id="2",
            outcome="success",
            correlation_id=str(uuid4()),
        )
        event3 = append_audit_event(
            session,
            tenant_id=tenant_id,
            actor_sub="user_1",
            action="action_3",
            resource_type="doc",
            resource_id="3",
            outcome="success",
            correlation_id=str(uuid4()),
        )
        session.commit()

        # Delete intermediate event
        session.delete(event2)
        session.commit()

        result = verify_tenant_audit_ledger(session, tenant_id)
        assert result.is_valid is False
        assert result.broken_sequence_id == event3.id
