"""Bima Saathi FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.config import ROOT_DIR
from backend.app.db.database import init_schema
from backend.app.kb.vector_store import get_vector_store
from backend.app.logging_utils import get_logger
from backend.app.routers.api_dashboard import router as dashboard_router
from backend.app.routers.ws_call import router as ws_call_router
from backend.app.routers import ws_groq_call

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_schema()
    store = get_vector_store()
    logger.info(
        "Bima Saathi API started | kb_chunks=%d | kb_backend=%s",
        len(store.chunks),
        store.embedding_backend,
    )
    # Initialize Groq pipeline
    ws_groq_call.init_pipeline()
    yield


app = FastAPI(
    title="Bima Saathi Voice Agent API",
    version="0.1.0",
    description="Real-time voice-to-voice insurance support & frontline assist prototype (Synthetic Mock Data).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard_router)
app.include_router(ws_call_router)
app.include_router(ws_groq_call.router)

# Serve built frontend SPA when deployed (e.g. Cloud Run)
_dist_dir = ROOT_DIR / "frontend" / "dist"
if _dist_dir.exists():
    app.mount("/", StaticFiles(directory=str(_dist_dir), html=True), name="spa")
