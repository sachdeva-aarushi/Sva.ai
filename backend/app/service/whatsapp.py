"""
WhatsApp outreach service for sva.ai.
"""
import asyncio
import logging
import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger("sva.ai.service.whatsapp")

WHATSAPP_API_URL = "https://graph.facebook.com/v19.0"


def _clean_phone_number(phone: Any) -> str:
    """Normalizes phone numbers to digits, prepending 91 for 10-digit Indian numbers."""
    if not phone:
        return ""
    digits = "".join(filter(str.isdigit, str(phone)))
    if len(digits) == 10:
        return f"91{digits}"
    return digits or str(phone).strip()


def send_whatsapp_caregiver_invite(
    caregiver_phone: str,
    caregiver_name: str,
    patient_name: str,
    care_type: str,
    city: str,
    urgency: str,
    match_id: str,
) -> bool:
    """
    Sends a WhatsApp template message to a caregiver inviting them to accept a job.
    Uses Meta Cloud API:
      POST https://graph.facebook.com/v19.0/{WHATSAPP_PHONE_NUMBER_ID}/messages
      Headers: Authorization: Bearer {WHATSAPP_TOKEN}
    """
    try:
        phone_number_id = (
            os.getenv("WHATSAPP_PHONE_NUMBER_ID")
            or os.getenv("META_WHATSAPP_PHONE_NUMBER_ID")
            or ""
        ).strip()
        whatsapp_token = (
            os.getenv("WHATSAPP_TOKEN")
            or os.getenv("META_WHATSAPP_TOKEN")
            or ""
        ).strip()

        if not phone_number_id or not whatsapp_token:
            logger.error(
                "WHATSAPP_CONFIG_MISSING: WHATSAPP_PHONE_NUMBER_ID or WHATSAPP_TOKEN is not set in environment."
            )
            return False

        clean_phone = _clean_phone_number(caregiver_phone)
        if not clean_phone:
            logger.error(f"INVALID_PHONE: Invalid caregiver phone '{caregiver_phone}'")
            return False

        url = f"{WHATSAPP_API_URL}/{phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {whatsapp_token}",
            "Content-Type": "application/json",
        }

        payload = {
            "messaging_product": "whatsapp",
            "to": clean_phone,
            "type": "template",
            "template": {
                "name": "caregiver_invite",
                "language": {"code": "en"},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": str(caregiver_name)},
                            {"type": "text", "text": str(patient_name)},
                            {"type": "text", "text": str(care_type)},
                            {"type": "text", "text": str(city)},
                            {"type": "text", "text": str(urgency)},
                        ],
                    },
                    {
                        "type": "button",
                        "sub_type": "quick_reply",
                        "index": "0",
                        "parameters": [{"type": "payload", "payload": f"ACCEPT_{match_id}"}],
                    },
                    {
                        "type": "button",
                        "sub_type": "quick_reply",
                        "index": "1",
                        "parameters": [{"type": "payload", "payload": f"DECLINE_{match_id}"}],
                    },
                ],
            },
        }

        logger.info(f"Sending caregiver invite to {clean_phone} for match {match_id}")
        with httpx.Client(timeout=15.0) as client:
            response = client.post(url, headers=headers, json=payload)

        if response.status_code in (200, 201):
            logger.info(f"Caregiver invite sent successfully for match {match_id}")
            return True
        else:
            logger.error(
                f"WHATSAPP_API_ERROR ({response.status_code}) on caregiver invite: {response.text}"
            )
            return False

    except Exception as e:
        logger.error(f"SEND_CAREGIVER_INVITE_CRASH: {e}", exc_info=True)
        return False


def send_whatsapp_patient_confirmation(
    patient_phone: str,
    patient_name: str,
    caregiver_name: str,
    care_type: str,
    distance_km: Any,
    session_id: Optional[str] = None,
) -> bool:
    """
    Sends a confirmation to the patient once a caregiver accepts.
    Template name: patient_confirmation
    Parameters: patient_name, caregiver_name, care_type, distance_km
    """
    try:
        phone_number_id = (
            os.getenv("WHATSAPP_PHONE_NUMBER_ID")
            or os.getenv("META_WHATSAPP_PHONE_NUMBER_ID")
            or ""
        ).strip()
        whatsapp_token = (
            os.getenv("WHATSAPP_TOKEN")
            or os.getenv("META_WHATSAPP_TOKEN")
            or ""
        ).strip()

        if not phone_number_id or not whatsapp_token:
            logger.error(
                "WHATSAPP_CONFIG_MISSING: WHATSAPP_PHONE_NUMBER_ID or WHATSAPP_TOKEN is not set in environment."
            )
            return False

        clean_phone = _clean_phone_number(patient_phone)
        if not clean_phone:
            logger.error(f"INVALID_PHONE: Invalid patient phone '{patient_phone}'")
            return False

        url = f"{WHATSAPP_API_URL}/{phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {whatsapp_token}",
            "Content-Type": "application/json",
        }

        try:
            dist_str = f"{float(distance_km):.1f}"
        except (ValueError, TypeError):
            dist_str = str(distance_km) if distance_km is not None else "0.0"

        payload = {
            "messaging_product": "whatsapp",
            "to": clean_phone,
            "type": "template",
            "template": {
                "name": "patient_confirmation",
                "language": {"code": "en"},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": str(patient_name)},
                            {"type": "text", "text": str(caregiver_name)},
                            {"type": "text", "text": str(care_type)},
                            {"type": "text", "text": dist_str},
                        ],
                    }
                ],
            },
        }

        logger.info(f"Sending patient confirmation to {clean_phone}")
        with httpx.Client(timeout=15.0) as client:
            response = client.post(url, headers=headers, json=payload)

        if response.status_code in (200, 201):
            logger.info("Patient confirmation sent successfully")
            return True
        else:
            logger.error(
                f"WHATSAPP_API_ERROR ({response.status_code}) on patient confirmation: {response.text}"
            )
            return False

    except Exception as e:
        logger.error(f"SEND_PATIENT_CONFIRMATION_CRASH: {e}", exc_info=True)
        return False


async def run_outreach_loop(patient_id: Any, matches: List[Any], urgency: str) -> None:
    """
    This runs as a background task. Contacts caregivers one by one in ranked order.

    Timeout per caregiver based on urgency:
      immediate -> 5 minutes
      same_day  -> 15 minutes
      routine   -> 30 minutes
    """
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

            # 1b. Update matches table: set status="outreach_sent" for this match
            try:
                supabase.table("matches").update({
                    "status": "outreach_sent",
                    "wa_sent_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", str(match_id)).execute()
            except Exception as e:
                logger.error(f"Error updating match {match_id} status to outreach_sent: {e}")

            # 1c. Call send_whatsapp_caregiver_invite()
            send_whatsapp_caregiver_invite(
                caregiver_phone=caregiver_phone,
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

                elif current_status == "declined":
                    logger.info(f"Caregiver {caregiver_id} DECLINED match {match_id}. Moving to next.")
                    break

            if matched_accepted:
                # Acceptance achieved; done!
                return

            if current_status != "declined":
                # Timeout reached
                logger.info(f"Match {match_id} timed out after {timeout_seconds}s. Marking as timed_out.")
                try:
                    supabase.table("matches").update({"status": "timed_out"}).eq("id", str(match_id)).execute()
                except Exception as e:
                    logger.error(f"Error marking match {match_id} as timed_out: {e}")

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
