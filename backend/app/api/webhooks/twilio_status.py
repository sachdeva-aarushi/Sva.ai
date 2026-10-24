import os
import logging
import urllib.parse
from fastapi import APIRouter, Request, HTTPException
from twilio.request_validator import RequestValidator

from app.api.deps import get_container

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/twilio", tags=["webhooks"])


def validate_twilio_request(request: Request, body_bytes: bytes, auth_token: str) -> bool:
    if not auth_token:
        return True
    signature = request.headers.get("X-Twilio-Signature")
    if not signature:
        return False
    validator = RequestValidator(auth_token)
    url = str(request.url)
    form_params = dict(urllib.parse.parse_qsl(body_bytes.decode("utf-8", errors="ignore")))
    return validator.validate(url, form_params, signature)


@router.post("/status")
async def twilio_status_webhook(request: Request):
    """
    Receives Twilio call status events:
    queued, initiated, ringing, in-progress, completed, busy, no-answer, failed, canceled.
    Updates call_attempts state and advances incident if call failed or unanswered.
    """
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN", "")
    body_bytes = await request.body()

    if auth_token and not validate_twilio_request(request, body_bytes, auth_token):
        logger.warning("Twilio status webhook signature validation failed")
        raise HTTPException(status_code=403, detail="Invalid Twilio Signature")

    form_params = dict(urllib.parse.parse_qsl(body_bytes.decode("utf-8", errors="ignore")))
    call_sid = form_params.get("CallSid")
    call_status = (form_params.get("CallStatus") or "").lower()
    answered_by = form_params.get("AnsweredBy")  # 'machine_start', 'human'
    duration = form_params.get("CallDuration")

    logger.info("Twilio status event: CallSid=%s, Status=%s, AnsweredBy=%s", call_sid, call_status, answered_by)

    container = get_container()
    emergency_service = getattr(container, "emergency_service", None)
    if not emergency_service:
        return {"status": "ok"}

    # Update call attempt if exists
    matched_attempt = None
    for attempt in emergency_service._call_attempts:
        if attempt.get("provider_sid") == call_sid:
            matched_attempt = attempt
            break

    if matched_attempt:
        outcome = call_status
        if answered_by and "machine" in answered_by:
            outcome = "machine"
        matched_attempt["outcome"] = outcome
        if duration:
            matched_attempt["duration"] = int(duration)
        emergency_service._update_attempt(matched_attempt)

        # If call ended with failure/busy/no-answer/machine, advance the ladder immediately
        if outcome in ("no-answer", "busy", "failed", "machine"):
            incident_id = matched_attempt.get("incident_id")
            if incident_id:
                await emergency_service.advance_incident(incident_id)

    return {"status": "ok"}
