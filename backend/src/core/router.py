from fastapi.routing import APIRouter

from src import dummy, echo, lessons, monitoring
from src.agents.views import router as agents_router
from src.auth.views import auth_router
from src.users.views import users_router

api_router = APIRouter()
api_router.include_router(monitoring.views.router)
api_router.include_router(monitoring.redis_views.router, prefix="/redis", tags=["redis"])
api_router.include_router(monitoring.rabbit_views.router, prefix="/rabbit", tags=["rabbit"])
api_router.include_router(echo.views.router, prefix="/echo", tags=["echo"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(dummy.views.router, prefix="/dummy", tags=["dummy"])
api_router.include_router(agents_router, prefix="/agents", tags=["agents"])
api_router.include_router(lessons.views.router, prefix="/lessons", tags=["lessons"])
