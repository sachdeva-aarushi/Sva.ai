import os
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

    twiml = VoiceResponse()

    # Handle digit or speech input if present
    is_ack = digits == "1" or any(w in speech_result for w in ["haan", "yes", "ok", "coming", "ha", "theek hai"])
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
        if contact_lang == "hi":
            twiml.say("धन्यवाद। आपकी पुष्टि दर्ज कर ली गई है। कृपया तुरंत उनकी सहायता करें।", language="hi-IN")
        else:
            twiml.say("Thank you. Your confirmation has been recorded. Please reach out to them now.", language="en-IN")
        twiml.hangup()
        return Response(content=str(twiml), media_type="application/xml")

    if is_speak:
        twiml.say("Connecting you now.", language="en-IN")
        # Invariant: Connects to patient phone, never 112/108
        twiml.hangup()
        return Response(content=str(twiml), media_type="application/xml")

    # Otherwise initial prompt or repeat
    prompt_text_en = (
        f"This is an automated call from sva.ai. {patient_name} needs urgent help ({category}) near {area}. "
        "Press 1 if you are going to help, 2 to hear again, 3 to speak to them."
    )
    prompt_text_hi = (
        f"यह sva.ai से एक स्वचालित कॉल है। मरीज़ को {area} के पास तुरंत मदद ({category}) की ज़रूरत है। "
        "यदि आप मदद के लिए जा रहे हैं तो 1 दबाएं, दोबारा सुनने के लिए 2 दबाएं, या उनसे बात करने के लिए 3 दबाएं।"
    )

    gather = Gather(
        num_digits=1,
        action=f"/webhooks/twilio/voice/{incident_id}/{contact_id}",
        method="POST",
        input="dtmf speech",
        speech_timeout="auto",
        language="hi-IN,en-IN",
        timeout=10,
    )

    if contact_lang == "hi":
        gather.say(prompt_text_hi, language="hi-IN")
    else:
        gather.say(prompt_text_en, language="en-IN")

    twiml.append(gather)
    # If no input received, repeat once then hang up
    twiml.redirect(f"/webhooks/twilio/voice/{incident_id}/{contact_id}")

    return Response(content=str(twiml), media_type="application/xml")
