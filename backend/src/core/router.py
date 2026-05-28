from fastapi.routing import APIRouter

from src import monitoring
from src.auth.views import auth_router
from src.lessons.views import lesson_views
from src.lessons.views.vocabulary_views import router as vocabulary_router
from src.users.views import users_router

api_router = APIRouter()
api_router.include_router(monitoring.views.router)
api_router.include_router(monitoring.redis_views.router, prefix="/redis", tags=["redis"])
api_router.include_router(monitoring.rabbit_views.router, prefix="/rabbit", tags=["rabbit"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(lesson_views.router, prefix="/lessons", tags=["lessons"])
api_router.include_router(vocabulary_router, prefix="/vocabulary", tags=["vocabulary"])
