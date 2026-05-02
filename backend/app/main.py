"""
OmniResolve v2 — FastAPI Application Entry Point
All routers, CORS, WebSocket, startup events configured here.
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine
from app.models import Base  # Import Base from models which has all table definitions

# Routers
from app.routers.public import router as public_router
from app.routers.complaints import router as complaints_router
from app.routers.customer360 import router as customer360_router
from app.routers.regulatory import router as regulatory_router
from app.routers.analytics import router as analytics_router
from app.routers.compliance import router as compliance_router
from app.routers.channels import router as channels_router

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

# ─── WebSocket Connection Manager ────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active.append(websocket)
        logger.info("WS connected. Total: %d", len(self.active))

    def disconnect(self, websocket: WebSocket):
        self.active.remove(websocket)
        logger.info("WS disconnected. Total: %d", len(self.active))

    async def broadcast(self, data: dict):
        import json
        payload = json.dumps(data)
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active.remove(ws)


ws_manager = ConnectionManager()


# ─── Application Lifecycle ───────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create all tables on startup if not exists (dev convenience)
    # Wrapped in try/except so the server starts even if DB is temporarily down
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("OmniResolve v2 started — tables verified ✓")
    except Exception as db_err:
        logger.warning(
            "⚠ Database not reachable at startup: %s\n"
            "  Server is running but DB-dependent routes will fail.\n"
            "  Fix: ensure PostgreSQL is running and DATABASE_URL is correct in backend/.env",
            db_err,
        )
    yield
    await engine.dispose()
    logger.info("OmniResolve v2 shutdown complete")


# ─── App Factory ─────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="OmniResolve AI v2",
        description="Unified Omni-Channel Customer Complaint Platform",
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(public_router)
    app.include_router(complaints_router)
    app.include_router(customer360_router)
    app.include_router(regulatory_router)
    app.include_router(analytics_router)
    app.include_router(compliance_router)
    app.include_router(channels_router)

    # WebSocket — real-time dashboard updates
    @app.websocket("/ws/dashboard")
    async def dashboard_ws(websocket: WebSocket):
        await ws_manager.connect(websocket)
        try:
            while True:
                # Keep alive; server pushes updates via broadcast()
                await asyncio.sleep(30)
                await websocket.send_text('{"type":"ping"}')
        except WebSocketDisconnect:
            ws_manager.disconnect(websocket)

    # Health check
    @app.get("/health", tags=["Health"])
    async def health():
        from app.genai.ollama_client import OllamaClient
        client = OllamaClient(settings.OLLAMA_BASE_URL)
        ollama_ok = await client.health_check()
        await client.aclose()
        return {
            "status": "ok",
            "version": settings.APP_VERSION,
            "ollama": "connected" if ollama_ok else "unreachable",
        }

    return app


app = create_app()
