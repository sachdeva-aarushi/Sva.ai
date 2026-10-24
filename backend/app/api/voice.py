import logging
import os
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Request

try:
    from engine.matcher import match_caregivers
except ImportError:
    try:
        from app.engine.matcher import match_caregivers
    except ImportError:
        def match_caregivers(lat: float, lng: float, care_type: str, urgency: str, language: str, limit: int = 5) -> List[Dict[str, Any]]:
            return []

try:
    from service.whatsapp import run_outreach_loop
except ImportError:
    try:
        from app.service.whatsapp import run_outreach_loop
    except ImportError:
        def run_outreach_loop(patient_id: Any, matches: List[Any], urgency: str) -> None:
            pass

logger = logging.getLogger("sva.ai.voice")

router = APIRouter(prefix="/voice", tags=["Voice Intake"])

# City -> Coordinates lookup dictionary
CITY_COORDS: Dict[str, Tuple[float, float]] = {
    "delhi": (28.6139, 77.2090),
    "new delhi": (28.6139, 77.2090),
    "mumbai": (19.0760, 72.8777),
    "bangalore": (12.9716, 77.5946),
    "bengaluru": (12.9716, 77.5946),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "kolkata": (22.5726, 88.3639),
    "pune": (18.5204, 73.8567),
    "ahmedabad": (23.0225, 72.5714),
    "jaipur": (26.9124, 75.7873),
    "lucknow": (26.8467, 80.9462),
    "chandigarh": (30.7333, 76.7794),
    "bhopal": (23.2599, 77.4126),
    "indore": (22.7196, 75.8577),
    "nagpur": (21.1458, 79.0882),
    "patna": (25.5941, 85.1376),
    "surat": (21.1702, 72.8311),
    "kochi": (9.9312, 76.2673),
}

_supabase_client = None


def get_supabase_client():
    """Lazily initialize or return cached Supabase client."""
    global _supabase_client
    if _supabase_client is not None:
        return _supabase_client

    url = (
        os.environ.get("SUPABASE_URL")
        or os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
        or ""
    )
    key = (
        os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        or os.environ.get("SUPABASE_KEY")
        or os.environ.get("SUPABASE_ANON_KEY")
        or ""
    )
    from supabase import create_client

    _supabase_client = create_client(url, key)
    return _supabase_client


@router.get("/health")
async def voice_health():
    """
    Health check endpoint for Exotel before connecting calls.
    Returns immediately with zero database calls.
    """
    return {"status": "ok"}


@router.post("/submit")
async def voice_submit(request: Request, background_tasks: BackgroundTasks):
    """
    Voice request confirmation endpoint called by Exotel Voicebot.
    Accepts JSON body, form data, or query params.
    Always returns HTTP 200 with structured JSON response.
    """
    try:
        # Step 1: Input parsing in exact order: JSON -> Form -> Query params
        raw_data: Optional[Dict[str, Any]] = None

        # 1. Try JSON body
        try:
            json_body = await request.json()
            if isinstance(json_body, dict) and json_body:
                raw_data = json_body
        except Exception:
            pass

        # 2. Fall back to form data
        if not raw_data:
            try:
                form_data = await request.form()
                if form_data:
                    raw_data = dict(form_data)
            except Exception:
                pass

        # 3. Fall back to query params
        if not raw_data:
            try:
                query_params = dict(request.query_params)
                if query_params:
                    raw_data = query_params
            except Exception:
                pass

        # 4. If all fail, return error
        if not raw_data:
            return {"success": False, "error": "Koi data nahi mila"}

        # Normalize dictionary keys to lowercase stripped strings
        params = {
            str(k).strip().lower(): v
            for k, v in raw_data.items()
            if v is not None
        }

        # Step 2: Validation
        chief_complaint = str(params.get("chief_complaint") or "").strip()
        city = str(params.get("city") or "").strip()

        if not chief_complaint or not city:
            return {
                "success": False,
                "error": "Zaruri jaankari nahi mili — takleef aur shahar batayein",
            }

        # Step 3: Normalization
        care_type_raw = str(params.get("care_type") or "").strip().lower()
        if care_type_raw in ["nurse", "paramedic", "gp_teleconsult", "specialist"]:
            care_type = care_type_raw
        else:
            care_type = "nurse"

        urgency_raw = str(params.get("urgency") or "").strip().lower()
        if urgency_raw in ["routine", "same_day", "immediate"]:
            urgency = urgency_raw
        else:
            urgency = "same_day"

        age_group_raw = str(params.get("age_group") or "").strip().lower()
        if age_group_raw in ["child", "adult", "elderly"]:
            age_group = age_group_raw
        else:
            age_group = "adult"

        raw_patient_name = params.get("patient_name")
        patient_name: Optional[str] = None
        if raw_patient_name is not None:
            cleaned_name = str(raw_patient_name).strip()
            if cleaned_name:
                patient_name = cleaned_name

        language = str(params.get("language") or "hi").strip().lower()
        if not language:
            language = "hi"

        caller_phone = str(params.get("caller_phone") or "+910000000000").strip()
        if not caller_phone:
            caller_phone = "+910000000000"

        # City -> coordinates lookup
        city_lookup = city.lower().strip()
        if city_lookup in CITY_COORDS:
            lat, lng = CITY_COORDS[city_lookup]
        else:
            logger.warning(
                f"City '{city}' not recognized in CITY_COORDS. Falling back to Delhi coordinates (28.6139, 77.2090)."
            )
            lat, lng = (28.6139, 77.2090)

        # Step 4: Generate session ID
        session_id = f"VOICE-{uuid4().hex[:8].upper()}"

        # Logging on request start (caller_phone as last 4 digits only)
        logger.info(
            f"Voice request received | session_id={session_id} | city={city} | "
            f"care_type={care_type} | urgency={urgency} | phone_last4={caller_phone[-4:]}"
        )

        # Step 5: Build patient_data dictionary
        patient_data = {
            "session_id": session_id,
            "chief_complaint": chief_complaint,
            "city": city,
            "care_type": care_type,
            "urgency": urgency,
            "patient_name": patient_name,
            "age_group": age_group,
            "language": language,
            "phone": caller_phone[-4:],
            "status": "pending_match",
            "source": "voice",
        }

        # Step 6: Supabase operations
        supabase = get_supabase_client()

        # Upsert patient
        upsert_res = (
            supabase.table("patients")
            .upsert(patient_data, on_conflict="session_id")
            .execute()
        )

        patient_id = None
        if upsert_res and hasattr(upsert_res, "data") and upsert_res.data:
            first_row = upsert_res.data[0]
            patient_id = first_row.get("id") or first_row.get("patient_id")

        if not patient_id:
            fetch_res = (
                supabase.table("patients")
                .select("id")
                .eq("session_id", session_id)
                .execute()
            )
            if fetch_res and hasattr(fetch_res, "data") and fetch_res.data:
                patient_id = fetch_res.data[0].get("id")

        if not patient_id:
            patient_id = str(uuid4())

        # Fetch caregivers: active & available
        supabase.table("caregivers").select("*").eq("status", "active").eq("is_available", True).execute()

        # Call match_caregivers from engine/matcher.py
        results = match_caregivers(lat, lng, care_type, urgency, language, limit=5)

        # If results is empty or None
        if not results:
            update_payload = {"status": "no_match_found"}
            if patient_id:
                supabase.table("patients").update(update_payload).eq("id", patient_id).execute()
            else:
                supabase.table("patients").update(update_payload).eq("session_id", session_id).execute()

            return {
                "success": False,
                "error": "Abhi aapke ilaake mein caregiver available nahi hai. Hum dhundhte hain aur WhatsApp par batayenge.",
            }

        # Top 5 matches into matches table
        matches_records = [
            {
                "patient_id": patient_id,
                "caregiver_id": match.get("id"),
                "rank": index + 1,
                "score": match.get("score"),
                "status": "pending",
            }
            for index, match in enumerate(results[:5])
        ]
        supabase.table("matches").insert(matches_records).execute()

        top = results[0]
        caregiver_name = top.get("name") or "Caregiver"
        distance_km = round(float(top.get("distance_km", 0.0)), 1)

        response_payload = {
            "success": True,
            "patient_id": str(patient_id),
            "session_id": session_id,
            "caregiver_name": caregiver_name,
            "distance_km": distance_km,
            "care_type": care_type,
            "urgency": urgency,
        }

        # Step 8: Fire WhatsApp outreach as BackgroundTask (never awaited inline)
        background_tasks.add_task(run_outreach_loop, patient_id, results, urgency)

        # Logging matched count and top match name on success
        logger.info(
            f"Voice request matched | session_id={session_id} | "
            f"matched_caregiver_count={len(results)} | top_match_name={caregiver_name}"
        )

        return response_payload

    except Exception as e:
        logger.error(f"Unhandled exception in voice_submit: {e}", exc_info=True)
        return {
            "success": False,
            "error": "Technical problem aa gayi. Please baad mein try karein.",
        }
