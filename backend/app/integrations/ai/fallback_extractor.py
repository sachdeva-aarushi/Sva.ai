import re
from typing import List, Dict, Any, Optional
from app.domain.models import SymptomItem
from app.integrations.ai.symptom_extractor import ISymptomExtractor


class DeterministicSymptomExtractor(ISymptomExtractor):
    """
    Deterministic rule-based clinical symptom extractor for Indian healthcare context.
    Recognizes English, Hindi, and Hinglish symptom terms, temporal patterns, and red flags.
    """

    SYMPTOM_DICTIONARY = [
        # Red flags / emergencies
        {
            "canonical": "chest_pain",
            "aliases": ["chest pain", "seene mein dard", "chhati me dard", "chest paining", "heart pain"],
            "category": "emergency",
            "is_red_flag": True,
        },
        {
            "canonical": "difficulty_breathing",
            "aliases": ["difficulty breathing", "saans lene mein dikkat", "saans phoolna", "breathlessness", "shortness of breath", "dyspnea"],
            "category": "emergency",
            "is_red_flag": True,
        },
        {
            "canonical": "diaphoresis_sweating",
            "aliases": ["sweating", "paseena", "paseene", "cold sweats"],
            "category": "emergency",
            "is_red_flag": True,
        },
        {
            "canonical": "unresponsive",
            "aliases": ["unresponsive", "behosh", "unconscious", "hosh nahi hai", "fainted"],
            "category": "emergency",
            "is_red_flag": True,
        },
        {
            "canonical": "sudden_vision_loss",
            "aliases": ["sudden vision loss", "aankhon ke aage andhera", "dikhayi nahi de raha", "vision loss"],
            "category": "emergency",
            "is_red_flag": True,
        },
        {
            "canonical": "severe_bleeding",
            "aliases": ["severe bleeding", "khoon beh raha", "heavy bleeding", "khoon nikal raha"],
            "category": "emergency",
            "is_red_flag": True,
        },
        # Nursing / Common home care
        {
            "canonical": "fever",
            "aliases": ["fever", "bukhar", "taap", "temperature", "body warm"],
            "category": "nurse",
            "is_red_flag": False,
        },
        {
            "canonical": "cough",
            "aliases": ["cough", "khansi", "balgham", "sukhi khansi"],
            "category": "nurse",
            "is_red_flag": False,
        },
        {
            "canonical": "abdominal_pain",
            "aliases": ["stomach pain", "pet dard", "abdominal pain", "pet mein dard", "tummy ache"],
            "category": "nurse",
            "is_red_flag": False,
        },
        {
            "canonical": "vomiting",
            "aliases": ["vomiting", "ulti", "qai", "nausea", "ji ghabrana"],
            "category": "nurse",
            "is_red_flag": False,
        },
        {
            "canonical": "wound_dressing",
            "aliases": ["wound", "dressing", "chot", "patti", "stitches", "taanke"],
            "category": "nurse",
            "is_red_flag": False,
        },
        {
            "canonical": "iv_infusion",
            "aliases": ["iv drip", "injection", "saline", "glucose bottle", "sui"],
            "category": "nurse",
            "is_red_flag": False,
        },
        {
            "canonical": "vital_monitoring",
            "aliases": ["sugar check", "bp check", "blood pressure", "vitals", "elderly care"],
            "category": "nurse",
            "is_red_flag": False,
        },
        # Paramedic / Urgent Trauma
        {
            "canonical": "fracture_trauma",
            "aliases": ["haddi toot gayi", "fracture", "accident", "gir gaye", "fall"],
            "category": "paramedic",
            "is_red_flag": False,
        },
        # GP Teleconsult
        {
            "canonical": "headache",
            "aliases": ["headache", "sar dard", "sir me dard", "migraine"],
            "category": "gp_teleconsult",
            "is_red_flag": False,
        },
        {
            "canonical": "anorexia_loss_of_appetite",
            "aliases": ["khaana nahi khaya", "loss of appetite", "bhookh nahi lag rahi"],
            "category": "gp_teleconsult",
            "is_red_flag": False,
        },
    ]

    DURATION_PATTERNS = [
        (r"(\d+)\s*(din|days|day)", lambda m: f"{m.group(1)} days"),
        (r"(\d+)\s*(ghante|ghanta|hours|hour|hrs)", lambda m: f"{m.group(1)} hours"),
        (r"(kal raat se|since last night|kal se)", lambda m: "since last night (~12 hours)"),
        (r"(aaj subah se|since morning)", lambda m: "since morning (~6 hours)"),
        (r"(do din se|2 din se|2 days)", lambda m: "2 days"),
    ]

    async def extract_symptoms(self, text: str, language: str = "Hindi") -> List[SymptomItem]:
        text_lower = text.lower()
        items: List[SymptomItem] = []

        # 1. Detect duration
        extracted_duration = None
        for pattern, formatter in self.DURATION_PATTERNS:
            match = re.search(pattern, text_lower)
            if match:
                extracted_duration = formatter(match)
                break

        # 2. Match symptoms
        matched_canonicals = set()
        for entry in self.SYMPTOM_DICTIONARY:
            canonical = entry["canonical"]
            if canonical in matched_canonicals:
                continue

            for alias in entry["aliases"]:
                if alias in text_lower:
                    matched_canonicals.add(canonical)
                    flags = []
                    severity = "moderate"
                    if entry["is_red_flag"]:
                        flags.append("RED_FLAG")
                        severity = "severe"
                    elif "severe" in text_lower or "bahut tez" in text_lower or "bohot" in text_lower:
                        severity = "severe"

                    items.append(
                        SymptomItem(
                            symptom=canonical,
                            duration=extracted_duration,
                            severity=severity,
                            flags=flags,
                        )
                    )
                    break

        # Fallback if no known tokens found
        if not items:
            items.append(
                SymptomItem(
                    symptom=text[:60],
                    duration=extracted_duration or "unspecified",
                    severity="moderate",
                    flags=[],
                )
            )

        return items
