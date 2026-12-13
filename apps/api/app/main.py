import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress

from dishka import make_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from .core.providers import CoreProvider
from .core.schemas import HealthResponse
from .features.auth.config import AuthSettings
from .features.auth.providers import AuthProvider
from .features.auth.routes import require_access
from .features.auth.routes import router as auth_router
from .features.auth.service import AuthService
from .features.auth.store import AuthStore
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

logger = logging.getLogger(__name__)


async def purge_auth(store: AuthStore) -> None:
    """Remove expired logins hourly and continue after database errors."""
    while True:
        await asyncio.sleep(3600)
        try:
            await run_in_threadpool(store.purge)
        except SQLAlchemyError:
            logger.error("Could not purge expired authentication sessions")


def create_app() -> FastAPI:
    """Compose the API and its feature providers."""
    container = make_container(
        CoreProvider(),
        ProfilesProvider(),
        ProxiesProvider(),
        BrowserProvider(),
        AuthProvider(),
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
        """Reconcile browser sessions and close shared resources on shutdown."""
        purge_task = None
        try:
            application.state.auth = await run_in_threadpool(
                container.get, AuthService
            )
            store = await run_in_threadpool(container.get, AuthStore)
            await run_in_threadpool(store.purge)
            purge_task = asyncio.create_task(purge_auth(store))
            sessions = await run_in_threadpool(
                container.get, BrowserSessionRepository
            )
            await run_in_threadpool(sessions.interrupt_unfinished)
            yield
        finally:
            if purge_task is not None:
                purge_task.cancel()
                with suppress(asyncio.CancelledError):
                    await purge_task
            await run_in_threadpool(container.close)

    app = FastAPI(title="chrysalis API", version="0.1.0", lifespan=lifespan)
    setup_dishka(container, app)
    register_profile_errors(app)
    register_browser_errors(app)
    register_proxy_errors(app)
    settings = container.get(AuthSettings)
    app.state.ws_origins = settings.ws_origins
    app.state.ws_internal_host = settings.ws_internal_host
    app.state.ws_loopback_host = settings.ws_loopback_host
    app.state.public_origin = settings.public_origin
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["Content-Disposition", "Retry-After"],
    )
    protected = APIRouter(dependencies=[Depends(require_access)])
    for router in (
        profiles_router,
        browser_router,
        sessions_router,
        proxies_router,
    ):
        protected.include_router(router)
    app.include_router(protected, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    app.include_router(stream_router, prefix="/api")

    @app.get("/health")
    def health() -> HealthResponse:
        """Report that the API is ready to accept requests."""
        return HealthResponse()

    return app


app = create_app()
