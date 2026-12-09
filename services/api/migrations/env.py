from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.db.base import Base
from app.db import models  # noqa: F401 - register model metadata
from app.patient_context import models as patient_context_models  # noqa: F401 - register M5 metadata
from app.clinical_rules import models as clinical_rule_models  # noqa: F401 - register M6 metadata
from app.evidence import models as evidence_models  # noqa: F401 - register M7 metadata
from app.ai_gateway import models as ai_gateway_models  # noqa: F401 - register M12 decision runs
from app.ai_gateway import review as ai_review_models  # noqa: F401 - register M12 draft reviews
from app.ai_gateway import finalisation as ai_finalisation_models  # noqa: F401 - register M12 draft finalisations

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
database_url = settings.database_url.get_secret_value()
if database_url.startswith("sqlite:///"):
    sqlite_path = Path(database_url[len("sqlite:///") :])
    if str(sqlite_path) not in {":memory:", ""}:
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
