from fastapi import APIRouter

from app.api.v1.endpoints import (
    intake,
    triage,
    matching,
    campaigns,
    requests,
    bookings,
    outbox,
)
from app.api.v1.sos import router as sos_router
from app.api.v1.incidents import router as incidents_router
from app.api.v1.chat import router as chat_router
from app.api.v1.carecompass import router as carecompass_router
from app.api.v1.endpoints.caregivers import router as caregivers_router

api_router = APIRouter()

api_router.include_router(intake.router)
api_router.include_router(triage.router)
api_router.include_router(matching.router)
api_router.include_router(campaigns.router)
api_router.include_router(requests.router)
api_router.include_router(bookings.router)
api_router.include_router(outbox.router)
api_router.include_router(sos_router)
api_router.include_router(incidents_router)
api_router.include_router(chat_router)
api_router.include_router(carecompass_router)
api_router.include_router(caregivers_router)
