from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .core.config import Settings
from .core.database import database_url
from .core.schemas import HealthResponse
from .features.browser.api.exception_handlers import register_browser_errors
from .features.browser.api.routes import router as browser_router
from .features.browser.api.routes import sessions_router
from .features.browser.api.stream import router as stream_router
from .features.browser.repositories.sessions import BrowserSessionRepository
from .features.browser.runtime.launcher import BrowserLauncher
from .features.profiles.api.exception_handlers import register_profile_errors
from .features.profiles.api.routes import router as profiles_router
from .features.profiles.repositories.profiles import ProfileRepository
from .features.proxies.api.exception_handlers import register_proxy_errors
from .features.proxies.api.routes import router as proxies_router
from .features.proxies.repositories.proxies import ProxyRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage the database pool and browser workers."""
    settings = Settings()
    engine = create_engine(
        database_url(settings),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )
    sessions = sessionmaker(engine)
    browser_sessions = BrowserSessionRepository(sessions)
    browser_settings = settings.browser
    launcher = BrowserLauncher(browser_settings, browser_sessions)
    app.state.profile_repository = ProfileRepository(sessions)
    app.state.proxy_repository = ProxyRepository(sessions)
    app.state.browser_launcher = launcher
    app.state.browser_sessions = browser_sessions
    app.state.browser_settings = browser_settings
    try:
        browser_sessions.interrupt_unfinished()
        yield
    finally:
        try:
            launcher.shutdown()
        finally:
            engine.dispose()


app = FastAPI(title="Chrysalis API", version="0.1.0", lifespan=lifespan)
register_profile_errors(app)
register_browser_errors(app)
register_proxy_errors(app)
app.include_router(profiles_router, prefix="/api")
app.include_router(browser_router, prefix="/api")
app.include_router(sessions_router, prefix="/api")
app.include_router(stream_router, prefix="/api")
app.include_router(proxies_router, prefix="/api")

# Expose the installed noVNC modules to the standalone HTML file.
for asset_group in ("core", "vendor"):
    directory = Path("/usr/share/novnc") / asset_group
    if directory.is_dir():
        app.mount(
            f"/api/browser/novnc/{asset_group}",
            CORSMiddleware(
                StaticFiles(directory=directory), allow_origins=["null"]
            ),
        )


@app.get("/health")
def health() -> HealthResponse:
    """Report that the API is ready to accept requests."""
    return HealthResponse()
