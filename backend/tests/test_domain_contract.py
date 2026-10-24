import pytest
from app.domain.enums import CareCategory, UrgencyLevel
from app.domain.contract import (
    ContractCareType,
    ContractUrgency,
    care_category_to_contract,
    contract_to_care_category,
    urgency_to_contract,
    contract_to_urgency,
)


def test_care_category_mapping_roundtrip():
    mapping = {
        CareCategory.PARAMEDIC: ContractCareType.PARAMEDIC_HOME_VISIT,
        CareCategory.NURSE: ContractCareType.NURSE,
        CareCategory.GP_TELECONSULT: ContractCareType.GP_TELECONSULT,
        CareCategory.SPECIALIST: ContractCareType.SPECIALIST,
        CareCategory.EMERGENCY: ContractCareType.EMERGENCY_REFERRAL,
    }

    for internal, contract in mapping.items():
        assert care_category_to_contract(internal) == contract
        assert care_category_to_contract(internal.value) == contract
        assert contract_to_care_category(contract) == internal
        assert contract_to_care_category(contract.value) == internal


def test_care_category_mapping_invalid():
    with pytest.raises(ValueError, match="Unknown internal care category"):
        care_category_to_contract("invalid_category")

    with pytest.raises(ValueError, match="Unknown contract care type"):
        contract_to_care_category("invalid_care_type")


def test_urgency_mapping_roundtrip():
    mapping = {
        UrgencyLevel.ROUTINE: ContractUrgency.ROUTINE,
        UrgencyLevel.SAME_DAY: ContractUrgency.SAME_DAY,
        UrgencyLevel.IMMEDIATE: ContractUrgency.IMMEDIATE,
    }

    for internal, contract in mapping.items():
        assert urgency_to_contract(internal) == contract
        assert urgency_to_contract(internal.value) == contract
        assert contract_to_urgency(contract) == internal
        assert contract_to_urgency(contract.value) == internal


def test_urgency_mapping_invalid():
    with pytest.raises(ValueError, match="Unknown urgency value"):
        urgency_to_contract("super_critical")

    with pytest.raises(ValueError, match="Unknown contract urgency value"):
        contract_to_urgency("super_critical")
