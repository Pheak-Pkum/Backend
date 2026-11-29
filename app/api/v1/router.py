from fastapi import APIRouter

from app.api.v1.routes import health, levels

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(levels.router, prefix="/levels", tags=["levels"])
