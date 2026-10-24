"""
Hackathon CareCompass contract enums and bidirectional mapping helpers.
Maps between internal care categories and hackathon contract care_type/urgency schemas.
"""
from enum import Enum
from typing import Union

from app.domain.enums import CareCategory, UrgencyLevel


class ContractCareType(str, Enum):
    """
    Hackathon care_type contract enum:
    care_type in {paramedic_home_visit, nurse, gp_teleconsult, specialist, emergency_referral}
    """
    PARAMEDIC_HOME_VISIT = "paramedic_home_visit"
    NURSE = "nurse"
    GP_TELECONSULT = "gp_teleconsult"
    SPECIALIST = "specialist"
    EMERGENCY_REFERRAL = "emergency_referral"


class ContractUrgency(str, Enum):
    """
    Hackathon urgency contract enum:
    urgency in {routine, same_day, immediate}
    """
    ROUTINE = "routine"
    SAME_DAY = "same_day"
    IMMEDIATE = "immediate"


# Convenience aliases matching hackathon naming
CareType = ContractCareType
Urgency = ContractUrgency


_INTERNAL_TO_CONTRACT_CARE_TYPE = {
    CareCategory.PARAMEDIC: ContractCareType.PARAMEDIC_HOME_VISIT,
    CareCategory.NURSE: ContractCareType.NURSE,
    CareCategory.GP_TELECONSULT: ContractCareType.GP_TELECONSULT,
    CareCategory.SPECIALIST: ContractCareType.SPECIALIST,
    CareCategory.EMERGENCY: ContractCareType.EMERGENCY_REFERRAL,
}

_CONTRACT_TO_INTERNAL_CARE_TYPE = {
    ContractCareType.PARAMEDIC_HOME_VISIT: CareCategory.PARAMEDIC,
    ContractCareType.NURSE: CareCategory.NURSE,
    ContractCareType.GP_TELECONSULT: CareCategory.GP_TELECONSULT,
    ContractCareType.SPECIALIST: CareCategory.SPECIALIST,
    ContractCareType.EMERGENCY_REFERRAL: CareCategory.EMERGENCY,
}


def care_category_to_contract(category: Union[CareCategory, str]) -> ContractCareType:
    """
    Maps internal CareCategory enum or string to the hackathon contract care_type enum.
    """
    if isinstance(category, str):
        try:
            category = CareCategory(category.lower())
        except ValueError:
            raise ValueError(f"Unknown internal care category: {category}")

    if category not in _INTERNAL_TO_CONTRACT_CARE_TYPE:
        raise ValueError(f"No contract mapping found for care category: {category}")
    return _INTERNAL_TO_CONTRACT_CARE_TYPE[category]


def contract_to_care_category(care_type: Union[ContractCareType, str]) -> CareCategory:
    """
    Maps hackathon contract care_type enum or string to the internal CareCategory enum.
    """
    if isinstance(care_type, str):
        try:
            care_type = ContractCareType(care_type.lower())
        except ValueError:
            raise ValueError(f"Unknown contract care type: {care_type}")

    if care_type not in _CONTRACT_TO_INTERNAL_CARE_TYPE:
        raise ValueError(f"No internal mapping found for contract care type: {care_type}")
    return _CONTRACT_TO_INTERNAL_CARE_TYPE[care_type]


def urgency_to_contract(urgency: Union[UrgencyLevel, str]) -> ContractUrgency:
    """
    Maps internal UrgencyLevel enum or string to the hackathon contract urgency enum.
    """
    val = urgency.value if isinstance(urgency, UrgencyLevel) else str(urgency).lower()
    try:
        return ContractUrgency(val)
    except ValueError:
        raise ValueError(f"Unknown urgency value: {urgency}")


def contract_to_urgency(urgency: Union[ContractUrgency, str]) -> UrgencyLevel:
    """
    Maps hackathon contract urgency enum or string to the internal UrgencyLevel enum.
    """
    val = urgency.value if isinstance(urgency, ContractUrgency) else str(urgency).lower()
    try:
        return UrgencyLevel(val)
    except ValueError:
        raise ValueError(f"Unknown contract urgency value: {urgency}")
