import os
import logging
from typing import List
from fastapi import APIRouter, Header, HTTPException, Depends

from app.api.deps import get_container, Container

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/internal", tags=["internal"])


@router.post("/tick")
async def internal_tick(
    x_cron_secret: str = Header(None, alias="X-Cron-Secret"),
    container: Container = Depends(get_container),
):
    """
    Cron tick endpoint called every 5 minutes (or on demand):
    1. Verifies X-Cron-Secret.
    2. Advances all open incidents in the call ladder / outbox.
    3. Handles check-ins and retries.
    """
    expected_secret = os.environ.get("CRON_SECRET", "")
    if expected_secret and x_cron_secret != expected_secret:
        logger.warning("Unauthorized /internal/tick access attempt")
        raise HTTPException(status_code=401, detail="Invalid Cron Secret")

    emergency_service = getattr(container, "emergency_service", None)
    advanced: List[str] = []

    if emergency_service:
        # Collect active unacknowledged incidents
        active_ids = [
            inc_id for inc_id, inc in emergency_service._incidents.items()
            if inc.get("status") in ("reported", "escalating")
        ]
        if emergency_service.supabase:
            try:
                res = (
                    emergency_service.supabase.table("incidents")
                    .select("id")
                    .in_("status", ["reported", "escalating"])
                    .execute()
                )
                if res.data:
                    active_ids = list(set(active_ids + [r["id"] for r in res.data]))
            except Exception:
                pass

        for inc_id in active_ids:
            try:
                await emergency_service.advance_incident(inc_id)
                advanced.append(inc_id)
            except Exception as e:
                logger.error("Error advancing incident %s: %s", inc_id, e)

    return {
        "status": "ok",
        "tick": "processed",
        "advanced_incidents": advanced,
        "count": len(advanced),
    }
