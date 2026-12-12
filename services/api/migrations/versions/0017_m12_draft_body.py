"""M12: store the draft body on each decision run (nullable; absent for runs recorded before this change).

Revision ID: 0017_m12_draft_body
Revises: 0016_m12_patient_context_replays
"""

import sqlalchemy as sa
from alembic import op

revision = "0017_m12_draft_body"
down_revision = "0016_m12_patient_context_replays"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("decision_runs") as batch:
        batch.add_column(sa.Column("draft_body", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("decision_runs") as batch:
        batch.drop_column("draft_body")
