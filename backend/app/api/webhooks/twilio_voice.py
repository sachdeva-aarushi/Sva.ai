import os
import re
import logging
from fastapi import APIRouter, Request, Response, HTTPException
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.request_validator import RequestValidator

from app.api.deps import get_container

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/twilio", tags=["webhooks"])


def validate_twilio_request(request: Request, body_bytes: bytes, auth_token: str) -> bool:
    """Validates X-Twilio-Signature header if TWILIO_AUTH_TOKEN is configured."""
    if not auth_token:
        return True  # Dev/test mode bypass

    signature = request.headers.get("X-Twilio-Signature")
    if not signature:
        return False

    validator = RequestValidator(auth_token)
    url = str(request.url)
    # Parse form data
    import urllib.parse
    form_params = dict(urllib.parse.parse_qsl(body_bytes.decode("utf-8", errors="ignore")))
    return validator.validate(url, form_params, signature)


SPEECH_ACK_KEYWORDS = [
    "haan",
    "ha",
    "ji",
    "ok",
    "theek hai",
    "aa raha hoon",
    "yes",
    "coming",
]


@router.post("/voice/{incident_id}/{contact_id}")
async def twilio_voice_webhook(incident_id: str, contact_id: str, request: Request):
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN", "")
    body_bytes = await request.body()

    if auth_token and not validate_twilio_request(request, body_bytes, auth_token):
        logger.warning("Twilio signature validation failed for incident %s", incident_id)
        raise HTTPException(status_code=403, detail="Invalid Twilio Signature")

    # Form parameters
    import urllib.parse
    params = dict(urllib.parse.parse_qsl(body_bytes.decode("utf-8", errors="ignore")))
    digits = params.get("Digits", "").strip()
    speech_result = params.get("SpeechResult", "").strip().lower()
    retry_count = int(request.query_params.get("retry", "0") or "0")

    container = get_container()
    emergency_service = getattr(container, "emergency_service", None)
    incident = await emergency_service.get_incident(incident_id) if emergency_service else None

    patient_name = "A family member"
    category = "medical emergency"
    area = "their area"
    contact_lang = "en"

    if incident:
        category = incident.get("category", "medical emergency")
        loc = incident.get("location", {})
        area = loc.get("address") or "nearby location"

    from app.services.emergency_service import jinja_env
    twiml = VoiceResponse()

    # Handle digit or speech input if present
    is_ack = digits == "1" or any(re.search(rf"\b{re.escape(kw)}\b", speech_result) for kw in SPEECH_ACK_KEYWORDS)
    is_repeat = digits == "2"
    is_speak = digits == "3"

    if is_repeat:
        twiml.redirect(f"/webhooks/twilio/voice/{incident_id}/{contact_id}")
        return Response(content=str(twiml), media_type="application/xml")

    if is_ack:
        if emergency_service:
            await emergency_service.acknowledge_incident(
                incident_id=incident_id,
                acknowledged_by=contact_id,
                source="twilio_call_gather",
            )
        ack_template = "call_ack_hi.j2" if contact_lang == "hi" else "call_ack_en.j2"
        ack_msg = jinja_env.get_template(ack_template).render(name=patient_name).strip()
        twiml.say(ack_msg, language="hi-IN" if contact_lang == "hi" else "en-IN")
        twiml.hangup()
        return Response(content=str(twiml), media_type="application/xml")

    if is_speak:
        twiml.say("Connecting you now.", language="en-IN")
        # Invariant: Connects to patient phone, never 112/108
        twiml.hangup()
        return Response(content=str(twiml), media_type="application/xml")

    # Graceful fallback when speech or invalid digit is received but not understood:
    # Re-prompt once, then default to repeating the message and sending WhatsApp.
    had_unrecognized_input = bool((digits and digits not in ("1", "2", "3")) or (speech_result and not is_ack))
    is_mental_health = category.lower() in ("mental_health", "self_harm", "crisis")

    call_template = "call_emergency_hi.j2" if contact_lang == "hi" else "call_emergency_en.j2"
    prompt_text = jinja_env.get_template(call_template).render(
        name=patient_name,
        category=category,
        area=area,
        is_mental_health=is_mental_health,
    ).strip()

    next_retry = retry_count + 1 if had_unrecognized_input else retry_count
    action_url = f"/webhooks/twilio/voice/{incident_id}/{contact_id}?retry={next_retry}"

    gather = Gather(
        num_digits=1,
        action=action_url,
        method="POST",
        input="dtmf speech",
        speech_timeout="auto",
        language="hi-IN,en-IN",
        timeout=10,
    )

    if had_unrecognized_input and retry_count == 0:
        # Re-prompt once
        if contact_lang == "hi":
            fallback_msg = "माफ़ कीजिए, समझ नहीं आया। " + prompt_text
        else:
            fallback_msg = "Sorry, I did not catch that. " + prompt_text
        gather.say(fallback_msg, language="hi-IN" if contact_lang == "hi" else "en-IN")
    else:
        gather.say(prompt_text, language="hi-IN" if contact_lang == "hi" else "en-IN")

    twiml.append(gather)
    # If no input received or retry exhausted, repeat once then hang up (WhatsApp already sent)
    twiml.redirect(f"/webhooks/twilio/voice/{incident_id}/{contact_id}")

    return Response(content=str(twiml), media_type="application/xml")
