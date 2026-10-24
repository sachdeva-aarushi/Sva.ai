import json
import uuid
import logging
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Form, File, UploadFile
from pydantic import BaseModel, Field

from app.api.deps import get_container, Container
from app.domain.models import CaregiverProfile
from app.domain.enums import CareCategory, VerificationStatus

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/caregivers", tags=["caregivers"])


class CaregiverPublicView(BaseModel):
    id: str
    name: str
    care_category: str
    skills: List[str] = Field(default_factory=list)
    qualifications: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    latitude: float
    longitude: float
    address: str
    rating: float = 4.5
    total_visits: int = 0
    available_slots: List[str] = Field(default_factory=list)
    verification_status: str = "verified"


class UpdateSlotsRequest(BaseModel):
    slots: List[str]


@router.post("/register")
async def register_caregiver(
    profile: str = Form(...),
    document: Optional[UploadFile] = File(None),
    container: Container = Depends(get_container),
):
    """
    Registers a new caregiver:
    - Accepts profile JSON + optional license document.
    - Saves document metadata / uploads to storage.
    - Status initialized as 'pending' until admin verification.
    """
    try:
        data: Dict[str, Any] = json.loads(profile)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid profile JSON: {e}")

    cg_id = data.get("id") or str(uuid.uuid4())
    doc_url = None

    if document:
        # Save file info
        doc_url = f"storage://documents/{cg_id}_{document.filename}"
        logger.info("Caregiver %s uploaded license document %s", cg_id, document.filename)

    caregiver = CaregiverProfile(
        id=cg_id,
        name=data.get("name", "Caregiver"),
        care_category=CareCategory(data.get("care_category", "nurse")),
        skills=data.get("skills", []),
        qualifications=data.get("qualifications", []),
        verification_status=VerificationStatus.PENDING,
        languages=data.get("languages", ["Hindi"]),
        latitude=float(data.get("latitude", 28.6139)),
        longitude=float(data.get("longitude", 77.2090)),
        address=data.get("address", "Delhi"),
        rating=float(data.get("rating", 4.5)),
        total_visits=int(data.get("total_visits", 0)),
        available_slots=data.get("available_slots", []),
        source_url=doc_url,
    )

    created = await container.caregiver_repo.create(caregiver)
    return {
        "status": "pending_verification",
        "caregiver_id": created.id,
        "name": created.name,
        "verification_status": created.verification_status.value,
        "document_url": doc_url,
    }


@router.patch("/{caregiver_id}/slots")
async def update_caregiver_slots(
    caregiver_id: str,
    req: UpdateSlotsRequest,
    container: Container = Depends(get_container),
):
    caregiver = await container.caregiver_repo.get_by_id(caregiver_id)
    if not caregiver:
        raise HTTPException(status_code=404, detail="Caregiver not found")

    caregiver.available_slots = req.slots
    updated = await container.caregiver_repo.update(caregiver)
    return {
        "caregiver_id": updated.id,
        "available_slots": updated.available_slots,
    }


@router.get("", response_model=List[CaregiverPublicView])
@router.get("/", response_model=List[CaregiverPublicView])
async def list_verified_caregivers(container: Container = Depends(get_container)):
    """
    Returns verified caregivers only with phone numbers masked/omitted.
    """
    # Fetch verified caregivers
    caregivers = await container.caregiver_repo.list_verified()
    public_views = [
        CaregiverPublicView(
            id=c.id,
            name=c.name,
            care_category=c.care_category.value,
            skills=c.skills,
            qualifications=c.qualifications,
            languages=c.languages,
            latitude=c.latitude,
            longitude=c.longitude,
            address=c.address,
            rating=c.rating,
            total_visits=c.total_visits,
            available_slots=c.available_slots,
            verification_status=c.verification_status.value,
        )
        for c in caregivers
    ]
    return public_views


@router.patch("/{caregiver_id}/verify")
async def verify_caregiver(
    caregiver_id: str,
    container: Container = Depends(get_container),
):
    caregiver = await container.caregiver_repo.get_by_id(caregiver_id)
    if not caregiver:
        raise HTTPException(status_code=404, detail="Caregiver not found")

    caregiver.verification_status = VerificationStatus.VERIFIED
    updated = await container.caregiver_repo.update(caregiver)
    return {
        "caregiver_id": updated.id,
        "verification_status": updated.verification_status.value,
        "status": "verified",
    }
