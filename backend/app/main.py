"""Guardian Circle FastAPI application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.adapter import AIAdapter
from app.api.actions import router as actions_router
from app.api.care import router as care_router
from app.api.health import router as health_router
from app.api.scam import router as scam_router
from app.api.sos import router as sos_router
from app.config import Settings, get_settings
from app.errors import register_error_handlers
from app.repo import SQLiteRepository


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create an isolated application instance."""

    active_settings = settings or get_settings()
    app = FastAPI(
        title="Guardian Circle API",
        version="0.1.0",
        description="Elder-care support API for the Guardian Circle demo.",
    )
    app.state.settings = active_settings
    app.state.ai_adapter = AIAdapter(active_settings)
    app.state.repository = SQLiteRepository(active_settings.database_url)
    app.state.repository.initialize()
    app.state.repository.seed_demo()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Idempotency-Key"],
    )
    register_error_handlers(app)
    app.include_router(health_router)
    app.include_router(care_router)
    app.include_router(sos_router)
    app.include_router(actions_router)
    app.include_router(scam_router)
    return app


app = create_app()
