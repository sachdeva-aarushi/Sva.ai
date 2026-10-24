"""
WhatsApp outreach service.
"""
import logging
from typing import Any, List

logger = logging.getLogger("sva.ai.service.whatsapp")


def run_outreach_loop(patient_id: Any, matches: List[Any], urgency: str) -> None:
    """
    Dispatches outreach messages to matched caregivers asynchronously via WhatsApp.
    """
    logger.info(
        f"Starting WhatsApp outreach loop | patient_id={patient_id} | "
        f"matches_count={len(matches) if matches else 0} | urgency={urgency}"
    )
