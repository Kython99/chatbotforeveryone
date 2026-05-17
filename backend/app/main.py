"""FastAPI application entry point — ChatbotForEveryone."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import sentry_sdk

from app.core.config import get_settings
from app.routers import auth, widgets, chat, rag, analytics
from app.models.database import Base
from app.core.database import engine

settings = get_settings()

# Sentry
if settings.app_env == "production" and "SENTRY_DSN" in settings.model_fields:
    sentry_sdk.init(dsn="https://example@sentry.io/123", environment=settings.app_env, traces_sample_rate=0.1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="AI chatbot SaaS platform — RAG-powered embeddable chat widget",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.allowed_origins.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(widgets.router, prefix="/widgets", tags=["widgets"])
app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(rag.router, prefix="/rag", tags=["rag"])
app.include_router(analytics.router, prefix="/analytics", tags=["analytics"])


@app.get("/health")
async def health():
    from app.core.database import get_redis
    db_status = "ok"
    redis_status = "ok"
    try:
        redis = await get_redis()
        await redis.ping()
    except Exception:
        redis_status = "error"
    return JSONResponse({"status": "healthy" if db_status == "ok" else "degraded", "database": db_status, "redis": redis_status, "version": settings.version})


@app.get("/")
async def root():
    return {"app": settings.app_name, "version": settings.version, "docs": "/docs"}