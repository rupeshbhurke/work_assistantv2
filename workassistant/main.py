from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from workassistant.api.chat import router as chat_router
from workassistant.api.repositories import router as repositories_router
from workassistant.api.scans import router as scans_router
from workassistant.api.websocket import router as ws_router
from workassistant.utils.logging import configure_logging, get_logger

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    log.info("workassistant_startup")
    yield
    log.info("workassistant_shutdown")


app = FastAPI(
    title="WorkAssistant",
    description="Personal Work Assistant — Reliable Git Repository Scanning",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(scans_router)
app.include_router(repositories_router)
app.include_router(chat_router)
app.include_router(ws_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "workassistant"}


@app.get("/")
async def root():
    return {
        "service": "WorkAssistant",
        "version": "0.1.0",
        "docs": "/docs",
    }
