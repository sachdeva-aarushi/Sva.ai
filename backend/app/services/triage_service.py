from typing import List, Tuple, Optional
from datetime import datetime, timezone

from app.domain.models import (
    PatientCase,
    TriageAssessment,
    EmergencySafetyPlan,
    SymptomItem,
)
from app.domain.enums import CareCategory, UrgencyLevel
from app.repositories.base import ITriageAssessmentRepository, IPatientCaseRepository
from app.core.exceptions import EntityNotFoundException, EmergencyTriageException
from app.core.config import settings


class TriageService:
    """
    Clinical triage engine and red-flag emergency router.
    Optimized for emergency recall and patient safety.
    """

    def __init__(
        self,
        triage_repo: ITriageAssessmentRepository,
        case_repo: IPatientCaseRepository,
    ):
        self.triage_repo = triage_repo
        self.case_repo = case_repo

    def evaluate_triage(self, case: PatientCase) -> TriageAssessment:
        red_flags: List[str] = []
        symptom_names = [s.symptom.lower() for s in case.extracted_symptoms]

        # Check for explicit RED_FLAG tag or symptom combinations
        has_chest_pain = any("chest_pain" in s or "chest pain" in s for s in symptom_names)
        has_sweating = any("sweating" in s or "paseena" in s for s in symptom_names)
        has_dyspnea = any("difficulty_breathing" in s or "breath" in s for s in symptom_names)
        has_unresponsive = any("unresponsive" in s or "behosh" in s for s in symptom_names)
        has_vision_loss = any("vision" in s for s in symptom_names)
        has_bleeding = any("bleeding" in s for s in symptom_names)

        for sym in case.extracted_symptoms:
            if "RED_FLAG" in sym.flags and sym.symptom not in red_flags:
                red_flags.append(sym.symptom)

        # Cardiac / Respiratory emergency combinations
        if has_chest_pain and (has_sweating or has_dyspnea):
            if "cardiac_cluster_chest_pain_sweating" not in red_flags:
                red_flags.append("cardiac_cluster_chest_pain_sweating")
        elif has_chest_pain:
            if "isolated_acute_chest_pain" not in red_flags:
                red_flags.append("isolated_acute_chest_pain")

        if has_unresponsive and "unresponsive_patient" not in red_flags:
            red_flags.append("unresponsive_patient")

        if has_vision_loss and "acute_vision_loss" not in red_flags:
            red_flags.append("acute_vision_loss")

        if has_bleeding and "severe_hemorrhage" not in red_flags:
            red_flags.append("severe_hemorrhage")

        # 1. EMERGENCY PATHWAY
        if red_flags:
            reasoning = (
                f"Emergency red flag(s) identified: {', '.join(red_flags)}. "
                "Patient presents high-acuity symptoms requiring immediate hospital emergency department evaluation."
            )
            recommended_action = (
                f"Immediate emergency escalation: Call {settings.EMERGENCY_PHONE_NUMBER} ambulance, "
                "proceed to the nearest emergency medical facility, and notify emergency contacts."
            )
            safety_plan = EmergencySafetyPlan(
                call_number=settings.EMERGENCY_PHONE_NUMBER,
                nearest_hospital_guidance="Proceed immediately to the nearest tertiary emergency department.",
                emergency_contact_advised=True,
                critical_warning="CRITICAL: Emergency condition detected. Do not wait for a home caregiver visit.",
            )

            # Minimal follow-up: in emergency, don't stall with non-essential questions
            follow_up = ["Are you currently in a safe seated/lying position while help is dispatched?"]

            return TriageAssessment(
                case_id=case.id,
                care_category=CareCategory.EMERGENCY,
                urgency=UrgencyLevel.IMMEDIATE,
                is_emergency=True,
                red_flags=red_flags,
                reasoning=reasoning,
                recommended_action=recommended_action,
                safety_escalation=safety_plan,
                follow_up_questions=follow_up,
                created_at=datetime.now(timezone.utc),
            )

        # 2. PARAMEDIC PATHWAY (Urgent non-cardiac trauma / immobilization)
        has_trauma = any("fracture" in s or "trauma" in s for s in symptom_names)
        if has_trauma:
            return TriageAssessment(
                case_id=case.id,
                care_category=CareCategory.PARAMEDIC,
                urgency=UrgencyLevel.IMMEDIATE,
                is_emergency=False,
                red_flags=[],
                reasoning="Acute musculoskeletal injury/trauma suspected. Paramedical stabilization and transport support required.",
                recommended_action="Dispatching qualified paramedic for immobilization, pain management, and hospital transfer if needed.",
                safety_escalation=None,
                follow_up_questions=["Can the patient move the affected limb or bear weight?"],
                created_at=datetime.now(timezone.utc),
            )

        # 3. NURSE PATHWAY (Fever, wound dressing, iv infusion, injections, elderly care)
        has_fever = any("fever" in s or "bukhar" in s for s in symptom_names)
        has_nursing = any(
            s in symptom_names
            for s in ["wound_dressing", "iv_infusion", "vital_monitoring", "vomiting", "abdominal_pain"]
        )

        if has_fever or has_nursing or (case.care_category_preference == CareCategory.NURSE):
            follow_ups: List[str] = []
            durations = [s.duration for s in case.extracted_symptoms if s.duration]
            if not durations:
                follow_ups.append("Kitne ghante ya din se bukhar/takleef hai? (Since how long have symptoms persisted?)")
            if not any(s.severity for s in case.extracted_symptoms):
                follow_ups.append("Kya mareez pani ya khana le pa rahe hain? (Is the patient tolerating fluids/food?)")

            return TriageAssessment(
                case_id=case.id,
                care_category=CareCategory.NURSE,
                urgency=UrgencyLevel.SAME_DAY,
                is_emergency=False,
                red_flags=[],
                reasoning="Symptoms indicate acute common illness or required nursing procedures (vitals check, medication administration, fluid hydration).",
                recommended_action="Dispatching certified home healthcare nurse for in-person clinical assessment and vital monitoring.",
                safety_escalation=None,
                follow_up_questions=follow_ups[:2],  # strictly limit to 2 questions max
                created_at=datetime.now(timezone.utc),
            )

        # 4. GP TELECONSULT PATHWAY (Mild symptoms, headache, loss of appetite, second opinion)
        return TriageAssessment(
            case_id=case.id,
            care_category=CareCategory.GP_TELECONSULT,
            urgency=UrgencyLevel.SAME_DAY if "severe" in case.symptom_text else UrgencyLevel.ROUTINE,
            is_emergency=False,
            red_flags=[],
            reasoning="Sub-acute symptoms suitable for immediate general practitioner teleconsultation and prescription.",
            recommended_action="Connecting with a registered General Practitioner (GP) for audio/video consultation.",
            safety_escalation=None,
            follow_up_questions=["Do you have any existing chronic conditions such as diabetes or hypertension?"],
            created_at=datetime.now(timezone.utc),
        )

    async def assess_case(self, case_id: str) -> TriageAssessment:
        case = await self.case_repo.get_by_id(case_id)
        if not case:
            raise EntityNotFoundException("PatientCase", case_id)

        assessment = self.evaluate_triage(case)
        return await self.triage_repo.save(assessment)

    async def get_assessment(self, case_id: str) -> TriageAssessment:
        assessment = await self.triage_repo.get_by_case_id(case_id)
        if not assessment:
            raise EntityNotFoundException("TriageAssessment", case_id)
        return assessment
