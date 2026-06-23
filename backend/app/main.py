from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings
from app.core.embedder import _get_client as warm_embedder
from app.utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Startup / shutdown lifecycle hook."""
    logger.info("Starting %s …", settings.PROJECT_NAME)

    # Ensure the eng_hub Qdrant collection exists before the first request.
    warm_embedder()
    logger.info(
        "Qdrant eng_hub collection ready on %s:%s",
        settings.QDRANT_HOST,
        settings.QDRANT_PORT,
    )

    yield
    logger.info("Shutting down %s", settings.PROJECT_NAME)


app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")
