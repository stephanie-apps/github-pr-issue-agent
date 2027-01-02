from fastapi import APIRouter

from app.features.triage.v1.router import triage_router

v1_router = APIRouter()


# PUBLIC ROUTES
v1_router.include_router(triage_router, prefix="/triage", tags=["Triage"])
