import os
import re
import logging
from typing import Set, Dict, Any
from fastapi import APIRouter, Request, HTTPException

from app.api.deps import get_container

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/whatsapp", tags=["webhooks"])

# In-memory idempotency cache for incoming messages
_PROCESSED_MESSAGE_IDS: Set[str] = set()


@router.post("")
@router.post("/")
async def whatsapp_webhook(request: Request):
    """
    Green-API WhatsApp webhook:
    1. Verifies GREEN_API_WEBHOOK_SECRET.
    2. Enforces idempotency on message ID.
    3. Parses YES (contact consent), OK/1 (incident acknowledgement), ACCEPT/DECLINE <match_id> (caregivers).
    """
    secret = os.environ.get("GREEN_API_WEBHOOK_SECRET", "")
    if secret:
        hdr_secret = request.headers.get("X-Green-API-Secret") or request.query_params.get("secret")
        if hdr_secret != secret:
            logger.warning("WhatsApp webhook unauthorized secret mismatch")
            raise HTTPException(status_code=401, detail="Unauthorized webhook secret")

    payload: Dict[str, Any] = await request.json()

    # Extract message ID
    msg_id = (
        payload.get("idMessage")
        or payload.get("message_id")
        or payload.get("id")
    )
    if msg_id:
        if msg_id in _PROCESSED_MESSAGE_IDS:
            logger.info("WhatsApp webhook duplicate ignored for msg_id: %s", msg_id)
            return {"status": "already_processed", "id": msg_id}
        _PROCESSED_MESSAGE_IDS.add(msg_id)

    # Extract sender phone
    sender = ""
    sender_data = payload.get("senderData", {})
    if isinstance(sender_data, dict):
        sender = sender_data.get("sender") or sender_data.get("chatId") or ""
    if not sender:
        sender = payload.get("sender") or payload.get("from") or ""
    sender = re.sub(r"[^\d+]", "", str(sender))

    # Extract text content
    text = ""
    msg_data = payload.get("messageData", {})
    if isinstance(msg_data, dict):
        text_data = msg_data.get("textMessageData", {})
        if isinstance(text_data, dict):
            text = text_data.get("textMessage", "")
        if not text:
            ext_data = msg_data.get("extendedTextMessageData", {})
            if isinstance(ext_data, dict):
                text = ext_data.get("text", "")
    if not text:
        text = str(payload.get("text") or payload.get("body") or "").strip()

    text_upper = text.strip().upper()
    logger.info("WhatsApp webhook received from %s: '%s'", sender[-4:] if len(sender) >= 4 else sender, text_upper)

    container = get_container()
    emergency_service = getattr(container, "emergency_service", None)
    response_service = getattr(container, "response_service", None)

    # 1. Contact Consent: YES
    if text_upper in ("YES", "HAAN", "HA"):
        # Update contact verification status in Supabase / in-memory
        if emergency_service and emergency_service.supabase:
            try:
                emergency_service.supabase.table("emergency_contacts").update({"verified": True}).eq("phone", sender).execute()
            except Exception as e:
                logger.warning("Error verifying contact via WhatsApp YES: %s", e)
        return {"status": "ok", "action": "contact_consent_verified"}

    # 2. Incident Acknowledge: OK or 1
    if text_upper in ("OK", "1", "THEEK HAI", "ACK"):
        if emergency_service:
            # Find open/reported/escalating incidents
            target_incident_id = None
            for inc_id, inc in emergency_service._incidents.items():
                if inc.get("status") in ("reported", "escalating"):
                    target_incident_id = inc_id
                    break

            if target_incident_id:
                await emergency_service.acknowledge_incident(
                    incident_id=target_incident_id,
                    acknowledged_by=sender or "whatsapp_contact",
                    source="whatsapp_ok",
                )
                return {"status": "ok", "action": "incident_acknowledged", "incident_id": target_incident_id}

        return {"status": "ok", "action": "acknowledged_no_active_incident"}

    # 3. Caregiver ACCEPT / DECLINE <request_id>
    accept_match = re.match(r"^(ACCEPT|DECLINE)\s+([A-Za-z0-9_-]+)", text_upper)
    if accept_match and response_service:
        action = accept_match.group(1).lower()
        request_id = accept_match.group(2)
        try:
            res = await response_service.process_webhook_response(
                request_id=request_id,
                response=action,
            )
            return {"status": "ok", "action": f"caregiver_{action}", "result": res}
        except Exception as e:
            logger.error("Caregiver response handling error: %s", e)
            return {"status": "error", "error": str(e)}

    return {"status": "ok", "action": "unhandled_message"}
