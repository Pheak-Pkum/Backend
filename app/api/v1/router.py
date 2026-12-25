from fastapi import APIRouter

from app.api.v1.routes import auth, game, health, leaderboard, levels, users

from app.api.v1.routes import content

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(levels.router, prefix="/levels", tags=["levels"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(game.router, prefix="/game", tags=["game"])
api_router.include_router(leaderboard.router, prefix="/leaderboard", tags=["leaderboard"])

api_router.include_router(content.router, prefix="/content", tags=["content"])