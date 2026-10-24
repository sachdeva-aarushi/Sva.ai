import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import SvaAIException
from app.api.v1.api import api_router
from api.voice import router as voice_router

# Configure structured logging
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("sva.ai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing sva.ai Care Navigation Engine...")
    logger.info(f"Environment: {settings.ENVIRONMENT} | Version: {settings.VERSION}")
    logger.info(
        f"Configured matching weights: Skill={settings.WEIGHT_SKILL}, "
        f"Distance={settings.WEIGHT_DISTANCE}, Availability={settings.WEIGHT_AVAILABILITY}, "
        f"Language={settings.WEIGHT_LANGUAGE}, Rating={settings.WEIGHT_RATING}"
    )
    yield
    logger.info("Shutting down sva.ai backend services.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "sva.ai is an AI-powered care navigation and caregiver matching platform built for India's home healthcare reality.\n\n"
        "Core Capabilities:\n"
        "- Voice-first and multilingual patient intake\n"
        "- Clinical triage and emergency red-flag escalation (Call 108 pathway)\n"
        "- Deterministic multi-signal caregiver matching engine (Haversine distance, skills, availability, language, rating)\n"
        "- Matching campaign orchestration, batching, and caregiver availability requests\n"
        "- Atomic booking claims with strict duplicate booking prevention\n"
        "- Provider-neutral messaging outbox with delivery state tracking"
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global Exception Handler
@app.exception_handler(SvaAIException)
async def sva_ai_exception_handler(request: Request, exc: SvaAIException):
    logger.warning(f"Domain Exception [{exc.code}]: {exc.message} on {request.url.path}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "path": request.url.path,
            }
        },
    )


@app.get("/", tags=["Health & Status"])
async def root():
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "docs_url": "/docs",
        "redoc_url": "/redoc",
        "api_v1_root": settings.API_V1_STR,
    }


@app.get("/health", tags=["Health & Status"])
async def health_check():
    return {
        "status": "healthy",
        "service": "sva.ai-backend",
        "version": settings.VERSION,
    }


# Include v1 API endpoints
app.include_router(api_router, prefix=settings.API_V1_STR)
app.include_router(voice_router)
