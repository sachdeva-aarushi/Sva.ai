import asyncio
import httpx
import os
import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("sva.ai.service.whatsapp")

GREEN_API_INSTANCE = os.getenv("GREEN_API_INSTANCE")
GREEN_API_TOKEN = os.getenv("GREEN_API_TOKEN")
OVERRIDE_CAREGIVER_PHONE = os.getenv("OVERRIDE_CAREGIVER_PHONE")

logger.info(f"Green API WhatsApp service loaded | instance={GREEN_API_INSTANCE}")
print(f"[STARTUP] Green API WhatsApp service loaded | instance={GREEN_API_INSTANCE}", flush=True)


def _get_chat_id(phone: Any) -> str:
    """Format phone number to Green API chat ID: <digits>@c.us"""
    if not phone:
        return ""
    clean = str(phone).replace("whatsapp:", "").replace("+", "").strip()
    return f"{clean}@c.us"


def send_whatsapp_caregiver_invite(caregiver_phone, caregiver_name, patient_name,
                                    care_type, city, urgency, match_id):
    try:
        instance = os.getenv("GREEN_API_INSTANCE") or GREEN_API_INSTANCE
        token = os.getenv("GREEN_API_TOKEN") or GREEN_API_TOKEN
        override = os.getenv("OVERRIDE_CAREGIVER_PHONE") or OVERRIDE_CAREGIVER_PHONE
        phone = override if override else caregiver_phone
        chat_id = _get_chat_id(phone)
        body = (
            f"Hi {caregiver_name}! New care request on SVA.ai.\n\n"
            f"Patient: {patient_name}\n"
            f"Care type: {care_type}\n"
            f"City: {city}\n"
            f"Urgency: {urgency}\n\n"
            f"Reply: ACCEPT {match_id} or DECLINE {match_id}"
        )
        url = f"https://api.green-api.com/waInstance{instance}/sendMessage/{token}"
        resp = httpx.post(url, json={"chatId": chat_id, "message": body}, timeout=15)
        resp.raise_for_status()
        logger.info(f"WhatsApp sent to {phone} via Green API")
        return True
    except Exception as e:
        logger.error(f"WhatsApp send failed: {e}")
        return False


def send_whatsapp_patient_confirmation(patient_phone, patient_name, caregiver_name, distance_km=None, *args, **kwargs):
    try:
        instance = os.getenv("GREEN_API_INSTANCE") or GREEN_API_INSTANCE
        token = os.getenv("GREEN_API_TOKEN") or GREEN_API_TOKEN
        chat_id = _get_chat_id(patient_phone)
        body = f"Hi {patient_name}! Your caregiver {caregiver_name} has accepted and is on the way. SVA.ai"
        url = f"https://api.green-api.com/waInstance{instance}/sendMessage/{token}"
        resp = httpx.post(url, json={"chatId": chat_id, "message": body}, timeout=15)
        resp.raise_for_status()
        logger.info(f"Patient confirmation sent to {patient_phone} via Green API")
        return True
    except Exception as e:
        logger.error(f"Patient confirmation WhatsApp failed: {e}")
        return False


async def run_outreach_loop(patient_id: Any, matches: List[Any], urgency: str) -> None:
    """
    Runs as a background task. Contacts caregivers one by one in ranked order via Green API.

    Timeout per caregiver based on urgency:
      immediate -> 5 minutes
      same_day  -> 15 minutes
      routine   -> 30 minutes
    """
    override_phone = os.getenv("OVERRIDE_CAREGIVER_PHONE") or OVERRIDE_CAREGIVER_PHONE

    logger.info(
        f"Starting Green API WhatsApp outreach loop | patient_id={patient_id} | "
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

            # Fetch caregiver phone from caregivers table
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

            # Update matches table: set status="pending" for this match
            try:
                supabase.table("matches").update({
                    "status": "pending",
                    "wa_sent_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", str(match_id)).execute()
            except Exception as e:
                logger.error(f"Error updating match {match_id} status to pending: {e}")

            # Send invite via Green API with phone override support
            phone = override_phone if override_phone else caregiver_phone
            send_whatsapp_caregiver_invite(
                caregiver_phone=phone,
                caregiver_name=caregiver_name,
                patient_name=patient_name,
                care_type=patient_care_type,
                city=patient_city,
                urgency=urgency,
                match_id=str(match_id),
            )

            # Poll matches table every 15 seconds until accepted, declined, or timed out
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
                return

            if current_status not in ("declined", "cancelled", "expired"):
                logger.info(f"Match {match_id} timed out after {timeout_seconds}s. Marking as cancelled.")
                try:
                    supabase.table("matches").update({"status": "cancelled"}).eq("id", str(match_id)).execute()
                except Exception:
                    try:
                        supabase.table("matches").update({"status": "expired"}).eq("id", str(match_id)).execute()
                    except Exception as e:
                        logger.error(f"Error marking match {match_id} as cancelled: {e}")

        # If all caregivers exhausted without acceptance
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
