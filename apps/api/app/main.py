from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .core.config import Settings
from .core.database import database_url
from .core.schemas import HealthResponse
from .features.browser.api.exception_handlers import register_browser_errors
from .features.browser.api.routes import router as browser_router
from .features.browser.runtime.launcher import BrowserLauncher
from .features.profiles.api.exception_handlers import register_profile_errors
from .features.profiles.api.routes import router as profiles_router
from .features.profiles.repositories.profiles import ProfileRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage the database pool and browser workers."""
    settings = Settings()
    engine = create_engine(
        database_url(settings),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )
    repository = ProfileRepository(sessionmaker(engine))
    launcher = BrowserLauncher(settings.browser)
    app.state.profile_repository = repository
    app.state.browser_launcher = launcher
    try:
        yield
    finally:
        try:
            launcher.shutdown()
        finally:
            engine.dispose()


app = FastAPI(title="Chrysalis API", version="0.1.0", lifespan=lifespan)
register_profile_errors(app)
register_browser_errors(app)
app.include_router(profiles_router, prefix="/api")
app.include_router(browser_router, prefix="/api")


@app.get("/health")
def health() -> HealthResponse:
    """Report that the API is ready to accept requests."""
    return HealthResponse()
