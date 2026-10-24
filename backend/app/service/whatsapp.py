"""
Twilio WhatsApp outreach service for sva.ai sandbox.
"""
import asyncio
import logging
import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("sva.ai.service.whatsapp")


class WhatsAppResult(int):
    """
    Subclass of int (like bool) that evaluates to True/False synchronously,
    compares equal to True/False, and is also awaitable if called with `await`.
    """
    def __new__(cls, val: bool):
        return super().__new__(cls, 1 if val else 0)

    def __bool__(self):
        return bool(int(self))

    def __eq__(self, other):
        return bool(int(self)) == other

    def __await__(self):
        async def _coro():
            return bool(int(self))
        return _coro().__await__()


def _format_whatsapp_number(phone: Any, fallback: Optional[str] = None) -> str:
    """Formats phone number to Twilio E.164 whatsapp:+... format."""
    if not phone and fallback:
        phone = fallback
    if not phone:
        return ""
    phone_str = str(phone).strip()
    if phone_str.startswith("whatsapp:"):
        phone_str = phone_str[len("whatsapp:"):].strip()
    digits = "".join(filter(str.isdigit, phone_str))
    if len(digits) == 10:
        phone_str = f"+91{digits}"
    elif not phone_str.startswith("+"):
        phone_str = f"+{phone_str}"
    return f"whatsapp:{phone_str}"


def send_whatsapp_caregiver_invite(
    caregiver_phone: str,
    caregiver_name: str,
    patient_name: str,
    care_type: str,
    city: str,
    urgency: str,
    match_id: str,
) -> WhatsAppResult:
    """
    Sends a plain text WhatsApp message to a caregiver via Twilio sandbox.
    """
    try:
        account_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
        auth_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
        from_number = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886").strip()
        sandbox_to = os.getenv("CAREGIVER_WHATSAPP_TO", "").strip()

        if not account_sid or not auth_token:
            logger.error("TWILIO_CONFIG_MISSING: TWILIO_ACCOUNT_SID or TWILIO_AUTH_TOKEN not set.")
            return WhatsAppResult(False)

        to_number = _format_whatsapp_number(caregiver_phone, fallback=sandbox_to)
        if not to_number:
            logger.error(f"INVALID_PHONE: Invalid caregiver phone {caregiver_phone}")
            return WhatsAppResult(False)

        from twilio.rest import Client

        client = Client(account_sid, auth_token)

        body = (
            f"Hi {caregiver_name}! New care request on sva.ai\n\n"
            f"Patient: {patient_name}\n"
            f"Needs: {care_type}\n"
            f"City: {city}\n"
            f"Urgency: {urgency}\n\n"
            f"Reply *ACCEPT {match_id}* to accept\n"
            f"Reply *DECLINE {match_id}* to decline"
        )

        message = client.messages.create(
            from_=from_number,
            to=to_number,
            body=body,
        )

        logger.info(f"WhatsApp sent to caregiver {caregiver_name}: {message.sid}")
        return WhatsAppResult(True)

    except Exception as e:
        logger.error(f"WhatsApp send failed: {e}")
        return WhatsAppResult(False)


def send_whatsapp_patient_confirmation(
    patient_phone: str,
    patient_name: str,
    caregiver_name: str,
    care_type: str,
    distance_km: Any,
    session_id: Optional[str] = None,
) -> WhatsAppResult:
    """
    Sends a confirmation to the patient once a caregiver accepts via Twilio sandbox.
    """
    try:
        account_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
        auth_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
        from_number = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886").strip()

        if not account_sid or not auth_token:
            logger.error("TWILIO_CONFIG_MISSING: TWILIO_ACCOUNT_SID or TWILIO_AUTH_TOKEN not set.")
            return WhatsAppResult(False)

        to_number = _format_whatsapp_number(patient_phone)
        if not to_number:
            logger.error(f"INVALID_PHONE: Invalid patient phone {patient_phone}")
            return WhatsAppResult(False)

        from twilio.rest import Client

        client = Client(account_sid, auth_token)

        body = (
            f"Hi {patient_name}! Your care request is confirmed.\n\n"
            f"Caregiver: {caregiver_name}\n"
            f"Service: {care_type}\n"
            f"Distance: {distance_km}km away\n\n"
            f"They will contact you shortly.\n"
            f"Reference: {session_id}"
        )

        message = client.messages.create(
            from_=from_number,
            to=to_number,
            body=body,
        )

        logger.info(f"Confirmation sent to patient {patient_name}: {message.sid}")
        return WhatsAppResult(True)

    except Exception as e:
        logger.error(f"Patient confirmation failed: {e}")
        return WhatsAppResult(False)


async def run_outreach_loop(patient_id: Any, matches: List[Any], urgency: str) -> None:
    """
    This runs as a background task. Contacts caregivers one by one in ranked order.

    Timeout per caregiver based on urgency:
      immediate -> 5 minutes
      same_day  -> 15 minutes
      routine   -> 30 minutes
    """
    OVERRIDE_CAREGIVER_PHONE = os.getenv("OVERRIDE_CAREGIVER_PHONE")

    logger.info(
        f"Starting WhatsApp outreach loop | patient_id={patient_id} | "
        f"matches_count={len(matches) if matches else 0} | urgency={urgency}"
    )

    try:
        from db.supabase_client import get_supabase_client
        supabase = get_supabase_client()
        if not supabase:
            logger.error("Database client unavailable for outreach loop.")
            return

        if not matches:
            logger.warning(f"No matches provided for patient {patient_id}.")
            try:
                supabase.table("patients").update({"status": "no_caregiver_found"}).eq("id", str(patient_id)).execute()
            except Exception as e:
                logger.error(f"Failed to update patient {patient_id} to no_caregiver_found: {e}")
            return

        # Determine timeout based on urgency
        urgency_str = str(urgency).lower().strip()
        if "immediate" in urgency_str:
            timeout_seconds = 5 * 60
        elif "same_day" in urgency_str or "sameday" in urgency_str:
            timeout_seconds = 15 * 60
        else:
            timeout_seconds = 30 * 60

        # Fetch patient info
        try:
            pat_res = supabase.table("patients").select("*").eq("id", str(patient_id)).execute()
            patient_data = pat_res.data[0] if (pat_res and pat_res.data) else {}
        except Exception as e:
            logger.error(f"Error fetching patient data for {patient_id}: {e}")
            patient_data = {}

        patient_name = patient_data.get("name") or "Patient"
        patient_city = patient_data.get("city") or "Delhi"
        patient_care_type = patient_data.get("care_type") or "nurse"
        patient_phone = patient_data.get("phone_number") or ""
        session_id = patient_data.get("session_id")

        any_accepted = False

        for match in matches:
            caregiver_id = match.get("caregiver_id") or match.get("id")
            if not caregiver_id:
                continue

            # Determine match_id in the matches table
            match_id = None
            if match.get("patient_id") and match.get("id"):
                match_id = match.get("id")
            else:
                try:
                    m_res = (
                        supabase.table("matches")
                        .select("id")
                        .eq("patient_id", str(patient_id))
                        .eq("caregiver_id", str(caregiver_id))
                        .execute()
                    )
                    if m_res and m_res.data:
                        match_id = m_res.data[0]["id"]
                except Exception as e:
                    logger.warning(f"Failed to look up match_id: {e}")

            if not match_id:
                match_id = str(match.get("id") or caregiver_id)

            # 1a. Fetch caregiver phone from caregivers table using match["caregiver_id"]
            caregiver_phone = None
            caregiver_name = match.get("name")
            try:
                cg_res = supabase.table("caregivers").select("*").eq("id", str(caregiver_id)).execute()
                if cg_res and cg_res.data:
                    cg_data = cg_res.data[0]
                    caregiver_phone = cg_data.get("whatsapp_number") or cg_data.get("phone_number")
                    if not caregiver_name:
                        caregiver_name = cg_data.get("name")
            except Exception as e:
                logger.error(f"Error fetching caregiver {caregiver_id}: {e}")

            if not caregiver_phone:
                caregiver_phone = match.get("phone_number") or match.get("whatsapp_number") or ""
            if not caregiver_name:
                caregiver_name = "Caregiver"

            # 1b. Update matches table: set status="pending" for this match
            try:
                supabase.table("matches").update({
                    "status": "pending",
                    "wa_sent_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", str(match_id)).execute()
            except Exception as e:
                logger.error(f"Error updating match {match_id} status to pending: {e}")

            # 1c. Call send_whatsapp_caregiver_invite() with phone override support
            phone = OVERRIDE_CAREGIVER_PHONE if OVERRIDE_CAREGIVER_PHONE else caregiver_phone
            send_whatsapp_caregiver_invite(
                caregiver_phone=phone,
                caregiver_name=caregiver_name,
                patient_name=patient_name,
                care_type=patient_care_type,
                city=patient_city,
                urgency=urgency,
                match_id=str(match_id),
            )

            # 1d. Poll matches table every 15 seconds until accepted, declined, or timed out
            start_time = time.time()
            matched_accepted = False

            while (time.time() - start_time) < timeout_seconds:
                await asyncio.sleep(15)
                try:
                    poll_res = supabase.table("matches").select("status").eq("id", str(match_id)).execute()
                    current_status = poll_res.data[0]["status"] if (poll_res and poll_res.data) else None
                except Exception as e:
                    logger.error(f"Error polling match status for match_id={match_id}: {e}")
                    current_status = None

                if current_status == "accepted":
                    logger.info(f"Caregiver {caregiver_id} ACCEPTED match {match_id}")
                    matched_accepted = True
                    any_accepted = True

                    # Send patient confirmation
                    distance_km = match.get("distance_km") or 2.5
                    send_whatsapp_patient_confirmation(
                        patient_phone=patient_phone,
                        patient_name=patient_name,
                        caregiver_name=caregiver_name,
                        care_type=patient_care_type,
                        distance_km=distance_km,
                        session_id=session_id,
                    )

                    try:
                        supabase.table("patients").update({
                            "status": "matched",
                            "matched_caregiver_id": str(caregiver_id),
                        }).eq("id", str(patient_id)).execute()
                    except Exception as e:
                        logger.error(f"Error updating patient status to matched: {e}")

                    break

                elif current_status in ("declined", "cancelled", "expired"):
                    logger.info(f"Caregiver {caregiver_id} DECLINED match {match_id}. Moving to next.")
                    break

            if matched_accepted:
                # Acceptance achieved; done!
                return

            if current_status not in ("declined", "cancelled", "expired"):
                # Timeout reached
                logger.info(f"Match {match_id} timed out after {timeout_seconds}s. Marking as cancelled.")
                try:
                    supabase.table("matches").update({"status": "cancelled"}).eq("id", str(match_id)).execute()
                except Exception:
                    try:
                        supabase.table("matches").update({"status": "expired"}).eq("id", str(match_id)).execute()
                    except Exception as e:
                        logger.error(f"Error marking match {match_id} as cancelled: {e}")

        # 2. If all caregivers exhausted without acceptance
        if not any_accepted:
            logger.warning(
                f"NO_CAREGIVER_FOUND: All caregivers exhausted without acceptance for patient {patient_id}. Updating patient status."
            )
            try:
                supabase.table("patients").update({"status": "no_caregiver_found"}).eq("id", str(patient_id)).execute()
            except Exception as e:
                logger.error(f"Error updating patient {patient_id} status to no_caregiver_found: {e}")

    except Exception as e:
        logger.error(f"RUN_OUTREACH_LOOP_CRASH: {e}", exc_info=True)
