"""M12 E4: record the Ollama model digest on each decision run (nullable; absent when unreadable).

Revision ID: 0015_m12_model_digest
Revises: 0014_m12_draft_finalisations
"""

import sqlalchemy as sa
from alembic import op

revision = "0015_m12_model_digest"
down_revision = "0014_m12_draft_finalisations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("decision_runs") as batch:
        batch.add_column(sa.Column("model_digest", sa.String(128), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("decision_runs") as batch:
        batch.drop_column("model_digest")
