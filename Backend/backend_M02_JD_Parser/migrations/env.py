"""Alembic's entry point for M02's migrations.

They run through `app.migrate()` (Platform_Core's `ai_core.migrate.upgrade`), which
hands Alembic the module's own engine; the bare alembic CLI is refused.
"""

from ai_core.alembic_env import run_online
from alembic import context
from backend_M02_JD_Parser import app  # noqa: F401 - registers every table on the metadata
from sqlmodel import SQLModel

run_online(context, target_metadata=SQLModel.metadata)
