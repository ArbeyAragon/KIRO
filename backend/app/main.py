"""Guardian Circle FastAPI application factory and production SPA host."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.agents.adapter import AIAdapter
from app.api.actions import router as actions_router
from app.api.care import router as care_router
from app.api.health import router as health_router
from app.api.scam import router as scam_router
from app.api.scans import router as scans_router
from app.api.sos import router as sos_router
from app.config import Settings, get_settings
from app.errors import register_error_handlers
from app.repo import SQLiteRepository

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
_BACKEND_ROOTS = frozenset({"api", "health", "docs", "redoc", "openapi.json"})


def _mount_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the Vite build and preserve backend routes and 404s."""

    root = dist.resolve()
    index = root / "index.html"
    assets = root / "assets"
    if not index.is_file():
        raise RuntimeError(f"Frontend index not found at {index}")
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="frontend-assets")

    @app.head("/", include_in_schema=False)
    async def frontend_root_head() -> FileResponse:
        return FileResponse(index)

    @app.get("/", include_in_schema=False)
    async def frontend_root() -> FileResponse:
        return FileResponse(index)

    @app.get("/{path:path}", include_in_schema=False)
    async def frontend_route(path: str) -> FileResponse:
        first_segment = path.split("/", 1)[0]
        if first_segment in _BACKEND_ROOTS:
            raise HTTPException(status_code=404, detail="Not Found")

        candidate = (root / path).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(candidate)
        if Path(path).suffix:
            raise HTTPException(status_code=404, detail="Not Found")
        return FileResponse(index)


def create_app(
    settings: Settings | None = None,
    *,
    frontend_dist: Path | None = None,
) -> FastAPI:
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
    app.include_router(scans_router)

    if frontend_dist is not None and frontend_dist.is_dir():
        _mount_frontend(app, frontend_dist)
    return app


app = create_app(frontend_dist=FRONTEND_DIST)
