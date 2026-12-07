"""FastAPI application entrypoint for Reel Factory."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..config import configure_logging, settings
from ..db import init_db
from .routes import router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging(settings.log_level)
    settings.media_root.mkdir(parents=True, exist_ok=True)
    init_db()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Reel Factory API",
        version="0.1.0",
        description="AI-powered short-form content production and growth engine consuming Creative Engineering Hub.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
