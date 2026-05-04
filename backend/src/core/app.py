from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from src.core.exception_handlers import register_exception_handlers
from src.core.lifespan import lifespan_setup
from src.core.logging import configure_logging
from src.core.request_context import register_request_context_middleware
from src.core.router import api_router


def get_app() -> FastAPI:
    """
    Get FastAPI application.

    This is the main constructor of an application.

    :return: application.
    """
    configure_logging()
    app = FastAPI(
        title="backend",
        lifespan=lifespan_setup,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_request_context_middleware(app)
    register_exception_handlers(app)
    app.include_router(router=api_router, prefix="/api")
    return app
