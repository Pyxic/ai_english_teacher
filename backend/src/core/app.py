from fastapi import FastAPI

from src.core.lifespan import lifespan_setup
from src.core.logging import configure_logging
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
    app.include_router(router=api_router, prefix="/api")
    return app
