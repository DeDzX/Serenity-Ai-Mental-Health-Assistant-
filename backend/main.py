"""
Adaptive Mental Health AI Assistant — Main Application
=======================================================

FastAPI application entry point. This module:
  1. Creates the FastAPI app with metadata
  2. Configures CORS for frontend access
  3. Mounts all API route modules
  4. Serves the frontend static files
  5. Provides health check endpoint

Run with:
  uvicorn backend.main:app --reload --port 8000
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import Config
from backend.routes import chat, history, profile


# ── Lifespan Events ─────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    print("=" * 60)
    print("  Adaptive Mental Health AI Assistant")
    print("  ------------------------------------")
    print(f"  Model:    {Config.LLM_MODEL}")
    print(f"  Server:   http://localhost:{Config.PORT}")
    print(f"  Data dir: {Config.DATA_DIR}")
    print("=" * 60)
    Config.ensure_dirs()
    yield
    # Shutdown
    print("Shutting down...")


# ── Create FastAPI App ──────────────────────────────────────────────

app = FastAPI(
    title="Adaptive Mental Health AI Assistant",
    description=(
        "A safe, adaptive, memory-enabled AI assistant that provides "
        "mental health support using structured reasoning, emotional "
        "understanding, and safety guardrails."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ── CORS Middleware ─────────────────────────────────────────────────
# Allow frontend (served from same origin or different port) to access API

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Mount API Routes ────────────────────────────────────────────────

app.include_router(chat.router)
app.include_router(history.router)
app.include_router(profile.router)


# ── Health Check ────────────────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model": Config.LLM_MODEL,
        "has_api_key": bool(Config.OPENROUTER_API_KEY),
    }


# ── Serve Frontend ─────────────────────────────────────────────────
# Mount the frontend directory as static files and serve index.html
# at the root path.

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="frontend")

    @app.get("/")
    async def serve_frontend():
        """Serve the main frontend page."""
        return FileResponse(str(FRONTEND_DIR / "index.html"))
else:
    @app.get("/")
    async def no_frontend():
        return {"message": "Frontend not found. API is running at /api/"}
