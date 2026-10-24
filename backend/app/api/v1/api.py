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

api_router = APIRouter()

api_router.include_router(intake.router)
api_router.include_router(triage.router)
api_router.include_router(matching.router)
api_router.include_router(campaigns.router)
api_router.include_router(requests.router)
api_router.include_router(bookings.router)
api_router.include_router(outbox.router)
