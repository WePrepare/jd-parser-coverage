from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from ai_core.modules_meta import ModuleStatus, module_status
from ai_core.signed_identity import install_from_env
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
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
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # With IDENTITY_SECRET set (the shell's), only the shell's signed X-Identity names
    # a caller; X-Role and X-Candidate-Id no longer do (FINDINGS B2). A deployment sets
    # AI_REQUIRE_SIGNED_IDENTITY=1 so a missing secret stops the boot, here, loudly.
    install_from_env()
    SQLModel.metadata.create_all(engine)
    log.info("M02 database tables created.")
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
