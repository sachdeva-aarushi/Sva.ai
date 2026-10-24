import logging
from typing import Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, Depends

from app.api.deps import get_container, Container

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sos", tags=["sos"])


class SOSRequest(BaseModel):
    user_id: str
    category: str = "medical_emergency"
    severity: str = "immediate"
    location: Dict[str, Any] = Field(default_factory=dict)
    source: str = "sos_button"


@router.post("")
@router.post("/")
async def trigger_sos(req: SOSRequest, container: Container = Depends(get_container)):
    emergency_service = getattr(container, "emergency_service", None)
    if not emergency_service:
        raise HTTPException(status_code=500, detail="Emergency service not initialized")

    incident = await emergency_service.start_incident(
        user_id=req.user_id,
        category=req.category,
        severity=req.severity,
        location=req.location,
        source=req.source,
    )

    return {
        "incident_id": incident["id"],
        "status": incident["status"],
        "severity": incident["severity"],
        "emergency_numbers": {
            "national_emergency": "112",
            "ambulance": "108",
            "mental_health_tele_manas": "14416",
        },
        "instructions": "Call 112 or 108 if in immediate life danger. Your verified contacts have been alerted.",
        "created_at": incident["created_at"],
    }
