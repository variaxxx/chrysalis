from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from dishka import make_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from starlette.concurrency import run_in_threadpool

from .core.providers import CoreProvider
from .core.schemas import HealthResponse
from .features.browser.api.exception_handlers import register_browser_errors
from .features.browser.api.routes import router as browser_router
from .features.browser.api.routes import sessions_router
from .features.browser.api.stream import router as stream_router
from .features.browser.providers import BrowserProvider
from .features.browser.repositories.sessions import BrowserSessionRepository
from .features.profiles.api.exception_handlers import register_profile_errors
from .features.profiles.api.routes import router as profiles_router
from .features.profiles.providers import ProfilesProvider
from .features.proxies.api.exception_handlers import register_proxy_errors
from .features.proxies.api.routes import router as proxies_router
from .features.proxies.providers import ProxiesProvider


def create_app() -> FastAPI:
    """Compose the API and its feature providers."""
    container = make_container(
        CoreProvider(), ProfilesProvider(), ProxiesProvider(), BrowserProvider()
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        """Reconcile browser sessions and close shared resources on shutdown."""
        try:
            sessions = await run_in_threadpool(
                container.get, BrowserSessionRepository
            )
            await run_in_threadpool(sessions.interrupt_unfinished)
            yield
        finally:
            await run_in_threadpool(container.close)

    app = FastAPI(title="Chrysalis API", version="0.1.0", lifespan=lifespan)
    setup_dishka(container, app)
    register_profile_errors(app)
    register_browser_errors(app)
    register_proxy_errors(app)
    app.include_router(profiles_router, prefix="/api")
    app.include_router(browser_router, prefix="/api")
    app.include_router(sessions_router, prefix="/api")
    app.include_router(stream_router, prefix="/api")
    app.include_router(proxies_router, prefix="/api")

    @app.get("/health")
    def health() -> HealthResponse:
        """Report that the API is ready to accept requests."""
        return HealthResponse()

    return app


app = create_app()
