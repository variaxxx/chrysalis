from contextlib import asynccontextmanager

from fastapi import FastAPI

from .core.config import Settings
from .core.schemas import HealthResponse
from .features.browser.api.exception_handlers import register_browser_errors
from .features.browser.api.routes import router as browser_router
from .features.browser.runtime.launcher import BrowserLauncher
from .features.profiles.api.exception_handlers import register_profile_errors
from .features.profiles.api.routes import router as profiles_router
from .features.profiles.repositories.profiles import ProfileRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load profiles at startup and close browser workers on exit."""
    settings = Settings()
    repository = ProfileRepository(settings.state_dir / "profiles.json")
    launcher = BrowserLauncher(settings)
    app.state.profile_repository = repository
    app.state.browser_launcher = launcher
    try:
        yield
    finally:
        launcher.shutdown()


app = FastAPI(title="Chrysalis API", version="0.1.0", lifespan=lifespan)
register_profile_errors(app)
register_browser_errors(app)
app.include_router(profiles_router, prefix="/api")
app.include_router(browser_router, prefix="/api")


@app.get("/health")
def health() -> HealthResponse:
    """Report that the API is ready to accept requests."""
    return HealthResponse()
