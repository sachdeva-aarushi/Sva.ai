from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.api.deps import get_container, Container

router = APIRouter(prefix="/incidents", tags=["incidents"])


class AckRequest(BaseModel):
    acknowledged_by: str
    source: Optional[str] = "api"


@router.get("/{incident_id}")
async def get_incident(incident_id: str, container: Container = Depends(get_container)):
    emergency_service = getattr(container, "emergency_service", None)
    if not emergency_service:
        raise HTTPException(status_code=500, detail="Emergency service unavailable")

    data = await emergency_service.get_incident(incident_id)
    if not data:
        raise HTTPException(status_code=404, detail="Incident not found")
    return data


@router.post("/{incident_id}/ack")
async def acknowledge_incident(incident_id: str, req: AckRequest, container: Container = Depends(get_container)):
    emergency_service = getattr(container, "emergency_service", None)
    if not emergency_service:
        raise HTTPException(status_code=500, detail="Emergency service unavailable")

    res = await emergency_service.acknowledge_incident(
        incident_id=incident_id,
        acknowledged_by=req.acknowledged_by,
        source=req.source or "api",
    )
    return res


@router.post("/{incident_id}/resolve")
async def resolve_incident(incident_id: str, container: Container = Depends(get_container)):
    emergency_service = getattr(container, "emergency_service", None)
    if not emergency_service:
        raise HTTPException(status_code=500, detail="Emergency service unavailable")

    res = await emergency_service.resolve_incident(incident_id=incident_id)
    return res


@router.post("/{incident_id}/false_alarm")
async def false_alarm_incident(incident_id: str, container: Container = Depends(get_container)):
    emergency_service = getattr(container, "emergency_service", None)
    if not emergency_service:
        raise HTTPException(status_code=500, detail="Emergency service unavailable")

    res = await emergency_service.false_alarm(incident_id=incident_id)
    return res
