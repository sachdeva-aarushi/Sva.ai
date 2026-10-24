import os
import logging
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, PlainTextResponse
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


# -----------------------------------------------------------------------------
# WhatsApp Webhook Endpoints
# -----------------------------------------------------------------------------
@app.get("/webhook/whatsapp", tags=["WhatsApp Webhook"])
async def verify_whatsapp_webhook(request: Request):
    """
    Meta verification handshake.
    Read query params: hub.mode, hub.verify_token, hub.challenge
    If hub.mode == "subscribe" and hub.verify_token == WHATSAPP_VERIFY_TOKEN:
      Return hub.challenge as plain text with status 200
    Else:
      Return 403
    """
    try:
        mode = request.query_params.get("hub.mode")
        verify_token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")

        expected_token = (
            os.getenv("WHATSAPP_VERIFY_TOKEN")
            or getattr(settings, "WHATSAPP_VERIFY_TOKEN", "sva_whatsapp_verify_token_2026")
        ).strip()

        if mode == "subscribe" and verify_token and verify_token == expected_token:
            logger.info("WhatsApp webhook verified successfully.")
            return PlainTextResponse(content=challenge or "", status_code=200)

        logger.warning(
            f"WhatsApp webhook verification failed. mode={mode}, token_match={verify_token == expected_token}"
        )
        return PlainTextResponse(content="Verification failed", status_code=403)
    except Exception as e:
        logger.error(f"Error in GET /webhook/whatsapp: {e}", exc_info=True)
        return PlainTextResponse(content="Error", status_code=403)


@app.post("/webhook/whatsapp", tags=["WhatsApp Webhook"])
async def receive_whatsapp_webhook(request: Request):
    """
    Receives caregiver button replies (ACCEPT or DECLINE).
    Always returns HTTP 200 with {"status": "ok"}.
    """
    try:
        body = await request.json()
        logger.info(f"Received WhatsApp webhook event: {body}")

        entries = body.get("entry", []) if isinstance(body, dict) else []
        for entry in entries:
            changes = entry.get("changes", [])
            for change in changes:
                value = change.get("value", {})
                messages = value.get("messages", [])
                for message in messages:
                    msg_type = message.get("type")
                    button_payload = None

                    if msg_type == "button":
                        button_payload = message.get("button", {}).get("payload")
                    elif msg_type == "interactive":
                        interactive = message.get("interactive", {})
                        btn_reply = interactive.get("button_reply", {})
                        button_payload = btn_reply.get("id") or btn_reply.get("payload")

                    if not button_payload:
                        logger.info(f"Non-button WhatsApp message type: {msg_type}")
                        continue

                    if "_" not in button_payload:
                        logger.warning(f"Unexpected button payload format: {button_payload}")
                        continue

                    action, match_id = button_payload.split("_", 1)
                    action = action.upper().strip()
                    match_id = match_id.strip()

                    try:
                        from db.supabase_client import get_supabase_client
                        sb = get_supabase_client()
                    except Exception as e:
                        logger.error(f"Failed to get Supabase client in webhook: {e}")
                        sb = None

                    if not sb:
                        continue

                    if action == "ACCEPT":
                        logger.info(f"Processing ACCEPT for match_id={match_id}")
                        # Update matches table: status="accepted" where id=match_id
                        sb.table("matches").update({
                            "status": "accepted",
                            "wa_response": "ACCEPT",
                            "wa_responded_at": datetime.now(timezone.utc).isoformat(),
                        }).eq("id", match_id).execute()

                        # Fetch match details to get patient_id and caregiver details
                        match_res = sb.table("matches").select("*").eq("id", match_id).execute()
                        if match_res and match_res.data:
                            match_row = match_res.data[0]
                            patient_id = match_row.get("patient_id")
                            caregiver_id = match_row.get("caregiver_id")

                            # Fetch caregiver details
                            cg_res = sb.table("caregivers").select("*").eq("id", caregiver_id).execute()
                            cg_name = cg_res.data[0].get("name") if (cg_res and cg_res.data) else "Caregiver"

                            # Fetch patient details
                            pat_res = sb.table("patients").select("*").eq("id", patient_id).execute()
                            if pat_res and pat_res.data:
                                pat_row = pat_res.data[0]
                                pat_phone = pat_row.get("phone_number")
                                pat_name = pat_row.get("name") or "Patient"
                                care_type = pat_row.get("care_type") or "nurse"
                                session_id = pat_row.get("session_id")
                                distance_km = 2.5

                                # Call send_whatsapp_patient_confirmation()
                                try:
                                    from service.whatsapp import send_whatsapp_patient_confirmation
                                except ImportError:
                                    from app.service.whatsapp import send_whatsapp_patient_confirmation

                                send_whatsapp_patient_confirmation(
                                    patient_phone=pat_phone,
                                    patient_name=pat_name,
                                    caregiver_name=cg_name,
                                    care_type=care_type,
                                    distance_km=distance_km,
                                    session_id=session_id,
                                )

                                # Update patient status to "matched"
                                sb.table("patients").update({
                                    "status": "matched",
                                    "matched_caregiver_id": caregiver_id,
                                }).eq("id", patient_id).execute()

                    elif action == "DECLINE":
                        logger.info(f"Processing DECLINE for match_id={match_id}")
                        # Update matches table: status="declined" where id=match_id
                        sb.table("matches").update({
                            "status": "declined",
                            "wa_response": "DECLINE",
                            "wa_responded_at": datetime.now(timezone.utc).isoformat(),
                        }).eq("id", match_id).execute()

    except Exception as e:
        logger.error(f"WEBHOOK_WHATSAPP_CRASH: {e}", exc_info=True)

    # Always return HTTP 200 with {"status": "ok"}
    return JSONResponse(status_code=200, content={"status": "ok"})

