import os
import logging
from typing import Optional
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Form, status
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import SvaAIException
from app.api.v1.api import api_router
from app.api.voice import router as voice_router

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
    import app.service.whatsapp as sw
    logger.info(f"Green API WhatsApp service loaded from: {getattr(sw, '__file__', 'unknown')}")
    logger.info(f"GREEN_API_INSTANCE = {os.getenv('GREEN_API_INSTANCE')}")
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

# Include internal cron tick and webhooks
from app.api.internal import router as internal_router
from app.api.webhooks.twilio_voice import router as twilio_voice_webhook_router
from app.api.webhooks.twilio_status import router as twilio_status_webhook_router
from app.api.webhooks.whatsapp import router as whatsapp_webhook_router

app.include_router(internal_router)
app.include_router(twilio_voice_webhook_router)
app.include_router(twilio_status_webhook_router)
app.include_router(whatsapp_webhook_router)


# -----------------------------------------------------------------------------
# WhatsApp Webhook Endpoints
# -----------------------------------------------------------------------------
@app.get("/webhook/whatsapp", tags=["WhatsApp Webhook"])
async def whatsapp_webhook_verify():
    return {"status": "ok"}


@app.post("/webhook/whatsapp", tags=["WhatsApp Webhook"])
async def whatsapp_webhook(request: Request):
    try:
        data = {}
        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type:
            data = await request.json()
        elif "form" in content_type:
            form_data = await request.form()
            data = dict(form_data)
        else:
            try:
                data = await request.json()
            except Exception:
                try:
                    form_data = await request.form()
                    data = dict(form_data)
                except Exception:
                    pass

        # Green API sends: data["body"]["messageData"]["textMessageData"]["textMessage"]
        # Sender: data["body"]["senderData"]["sender"]  e.g. "919667162638@c.us"
        message_data = data.get("body", {}) if isinstance(data.get("body"), dict) else data
        text = (
            message_data.get("messageData", {})
            .get("textMessageData", {})
            .get("textMessage", "")
        )
        if not text and isinstance(data.get("body"), str):
            text = data.get("body")
        if not text and "Body" in data:
            text = data.get("Body")
        if not text and "body" in data and isinstance(data.get("body"), str):
            text = data.get("body")

        raw_text = str(text or "").strip()
        sender = message_data.get("senderData", {}).get("sender", "")
        logger.info(f"WhatsApp webhook received: text='{raw_text}', sender='{sender}'")

        parts = raw_text.split()
        if len(parts) >= 2 and parts[0].upper() in ("ACCEPT", "DECLINE"):
            action = parts[0].upper()
            match_id = parts[1]
            new_status = "accepted" if action == "ACCEPT" else "declined"

            from app.db.supabase_client import get_supabase_client
            supabase = get_supabase_client()
            if supabase:
                supabase.table("matches").update({"status": new_status}).eq("id", match_id).execute()

                if action == "ACCEPT":
                    # Fetch match to get patient_id and caregiver details
                    try:
                        match = supabase.table("matches").select(
                            "*, caregivers(name, distance_km), patients(phone_number, name)"
                        ).eq("id", match_id).single().execute()
                    except Exception:
                        try:
                            match = supabase.table("matches").select(
                                "*, caregivers(name), patients(phone_number, name)"
                            ).eq("id", match_id).single().execute()
                        except Exception:
                            match = None

                    if match and match.data:
                        patient = match.data.get("patients", {}) or {}
                        caregiver = match.data.get("caregivers", {}) or {}
                        patient_id = match.data.get("patient_id")

                        from app.service.whatsapp import send_whatsapp_patient_confirmation

                        # Send confirmation to patient
                        import inspect
                        conf_res = send_whatsapp_patient_confirmation(
                            patient_phone=patient.get("phone_number"),
                            patient_name=patient.get("name", "Patient"),
                            caregiver_name=caregiver.get("name"),
                            care_type=match.data.get("care_type", "nurse"),
                            distance_km=caregiver.get("distance_km", 0),
                            session_id=match_id,
                        )
                        if inspect.isawaitable(conf_res):
                            await conf_res

                        # Update patient status
                        supabase.table("patients").update(
                            {"status": "matched"}
                        ).eq("id", patient_id).execute()

    except Exception as e:
        logger.error(f"Webhook error: {e}")

    return {"status": "ok"}


