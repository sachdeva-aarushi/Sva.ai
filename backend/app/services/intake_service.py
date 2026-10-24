import uuid
from typing import Optional, List
from datetime import datetime, timezone

from app.domain.models import PatientCase, SymptomItem
from app.domain.enums import IntakeChannel, CareCategory
from app.schemas.intake import IntakeCreateRequest, IntakeUpdateRequest
from app.repositories.base import IPatientCaseRepository
from app.integrations.ai.symptom_extractor import ISymptomExtractor
from app.core.exceptions import EntityNotFoundException


class IntakeService:
    def __init__(
        self,
        case_repo: IPatientCaseRepository,
        symptom_extractor: ISymptomExtractor,
    ):
        self.case_repo = case_repo
        self.symptom_extractor = symptom_extractor

    async def create_case(self, request: IntakeCreateRequest) -> PatientCase:
        case_id = f"case_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc)

        # Extract structured symptoms using extractor (fallback or LLM)
        extracted = await self.symptom_extractor.extract_symptoms(
            text=request.symptom_text,
            language=request.preferred_language,
        )

        # Default coordinates for common Indian cities if coordinates missing
        lat = request.latitude
        lon = request.longitude
        if lat is None or lon is None:
            if request.city.lower() in ["delhi", "new delhi"]:
                lat, lon = 28.6315, 77.2167
            elif request.city.lower() == "mumbai":
                lat, lon = 19.0760, 72.8777
            elif request.city.lower() == "bangalore":
                lat, lon = 12.9716, 77.5946

        # Mask sensitive patient phone for privacy while retaining last 4 digits
        masked_phone = None
        if request.patient_phone:
            raw_phone = request.patient_phone.strip()
            if len(raw_phone) >= 4:
                masked_phone = f"+91-XXXXX-{raw_phone[-4:]}"
            else:
                masked_phone = raw_phone

        patient_case = PatientCase(
            id=case_id,
            channel=request.channel,
            patient_name=request.patient_name or "Confidential Patient",
            patient_age=request.patient_age,
            patient_gender=request.patient_gender,
            patient_phone=masked_phone,
            city=request.city,
            location_address=request.location_address,
            latitude=lat,
            longitude=lon,
            preferred_language=request.preferred_language,
            symptom_text=request.symptom_text,
            extracted_symptoms=extracted,
            scheduling_preference=request.scheduling_preference or "same_day",
            care_category_preference=request.care_category_preference,
            created_at=now,
            updated_at=now,
        )

        return await self.case_repo.create(patient_case)

    async def get_case(self, case_id: str) -> PatientCase:
        case = await self.case_repo.get_by_id(case_id)
        if not case:
            raise EntityNotFoundException("PatientCase", case_id)
        return case

    async def update_case(self, case_id: str, request: IntakeUpdateRequest) -> PatientCase:
        case = await self.get_case(case_id)

        update_dict = request.model_dump(exclude_unset=True)
        if "symptom_text" in update_dict and update_dict["symptom_text"]:
            extracted = await self.symptom_extractor.extract_symptoms(
                text=update_dict["symptom_text"],
                language=case.preferred_language,
            )
            case.extracted_symptoms = extracted
            case.symptom_text = update_dict["symptom_text"]

        for key, val in update_dict.items():
            if key != "symptom_text" and hasattr(case, key):
                setattr(case, key, val)

        return await self.case_repo.update(case)

    async def submit_symptoms(
        self,
        case_id: str,
        symptom_text: Optional[str] = None,
        symptoms: Optional[List[SymptomItem]] = None,
    ) -> PatientCase:
        case = await self.get_case(case_id)
        if symptoms:
            case.extracted_symptoms = symptoms
        elif symptom_text:
            case.symptom_text = symptom_text
            extracted = await self.symptom_extractor.extract_symptoms(
                text=symptom_text,
                language=case.preferred_language,
            )
            case.extracted_symptoms = extracted

        return await self.case_repo.update(case)
