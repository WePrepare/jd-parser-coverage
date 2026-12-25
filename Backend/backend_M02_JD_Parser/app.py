from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from ai_core import capacity
from ai_core.modules_meta import ModuleStatus, module_status
from ai_core.signed_identity import install_from_env
from ai_core.student_keys import ActingStudentMiddleware
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlmodel import SQLModel, create_engine

from backend_M02_JD_Parser.router import router
from backend_M02_JD_Parser.workspace import router as workspace_router

log = logging.getLogger("uvicorn.error")

#: SQLite here by default; `M02_DATABASE_URL` points it elsewhere (Postgres in a
#: deployment), as every later module already allows. The SQLite-only
#: `check_same_thread` argument is passed only to SQLite.
#:
#: The default file sits in Backend/ wherever the server is started from, as
#: in every later module. A bare `sqlite:///dev_m02.db` followed the working
#: directory: started from the repo root, M02 quietly opened a second, empty
#: database there and every JD a student had saved seemed gone.
BACKEND = Path(__file__).resolve().parents[1]
DATABASE_URL = os.getenv("M02_DATABASE_URL", f"sqlite:///{(BACKEND / 'dev_m02.db').as_posix()}")
SQLITE = DATABASE_URL.startswith("sqlite")
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if SQLITE else {},
    # A SQLite file: nobody waits for a connection (`ai_core.capacity` says why).
    **(capacity.sqlite_pool() if SQLITE and make_url(DATABASE_URL).database else {}),
)
if SQLITE:

    @event.listens_for(engine, "connect")
    def _pragmas(dbapi, _record) -> None:  # noqa: ANN001
        """As every other module: readers don't stop a writer, and a second writer waits."""
        cursor = dbapi.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()
MIGRATIONS = Path(__file__).with_name("migrations")


def migrate(target=None) -> None:
    """Bring M02's schema to the newest revision in migrations/. Idempotent.

    Until 2026-12-20 this was create_all, which never changes a table that exists, so a
    column added to a model never reached a running database (readiness scan, high).
    Platform_Core's `ai_core.migrate.upgrade` runs the revisions now. A database made by
    create_all is stamped at the baseline first and kept as it is. Core's own adoption
    finds a module's tables by their `m02_` prefix, which M02's tables predate, so here
    they are found by the models' own table names.
    """
    from ai_core.migrate import upgrade, version_table
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import inspect

    target = target or engine
    names = set(inspect(target).get_table_names())
    if version_table("m02") not in names and names & set(SQLModel.metadata.tables):
        with target.begin() as connection:
            cfg = Config()
            cfg.set_main_option("script_location", str(MIGRATIONS))
            cfg.set_main_option("version_table", version_table("m02"))
            cfg.attributes["connection"] = connection
            command.stamp(cfg, "0001")
        log.info("M02: existing database adopted at revision 0001")
    upgrade("m02", target, str(MIGRATIONS))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # With IDENTITY_SECRET set (the shell's), only the shell's signed X-Identity names
    # a caller; X-Role and X-Candidate-Id no longer do (FINDINGS B2). A deployment sets
    # AI_REQUIRE_SIGNED_IDENTITY=1 so a missing secret stops the boot, here, loudly.
    install_from_env()
    # Requests here wait for a model. They wait in threads, so there must be enough of them.
    capacity.install()
    migrate()
    log.info("M02 database at the newest migration.")
    yield


app = FastAPI(title="M02 — JD Parser & Coverage Planner", version="0.1.0", lifespan=lifespan)

#: Loopback origins only. Browsers reach this API through a same-origin proxy
#: (the platform shell, or this module's own Vite dev server), so CORS is never
#: what lets the product work. Open to every origin ("*") with the identity
#: headers allowed, any website a student had open could call this API on
#: their machine and claim to be anyone (Deployment_Analysis FINDINGS B4).
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

#: A student's request is their work: its model calls use their own Groq key when they
#: saved one (`ai_core.student_keys`), and only theirs with STUDENT_KEYS=required.
app.add_middleware(ActingStudentMiddleware)

app.include_router(router)
# Saved jobs and resume tailoring (2026-11-17): what each student is working on.
app.include_router(workspace_router)


@app.get("/status", response_model=ModuleStatus, tags=["meta"])
def status() -> ModuleStatus:
    """What the PLATFORM registry says this module is.

    Deliberately not this module's own opinion of itself: the registry in
    Platform_Core is what the shell and the gateway read, and the two
    disagreeing is worth being able to see in one request.
    """
    return module_status("M02")


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok", "module": "M02"}
