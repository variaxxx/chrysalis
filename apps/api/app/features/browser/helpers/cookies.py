import asyncio
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from time import time

from camoufox.async_api import AsyncCamoufox
from playwright.async_api import BrowserContext, Error


class CookieStoreError(Exception):
    """The browser could not access the persistent cookie store."""


@asynccontextmanager
async def _cookie_context(
    directory: Path, os_type: str
) -> AsyncGenerator[BrowserContext, None]:
    """Open the stopped profile in an offline context for cookie access."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key.upper() != "CHRYSALIS_DATABASE_URL"
    }
    try:
        async with AsyncCamoufox(
            headless=True,
            offline=True,
            geoip=False,
            os=os_type,
            user_data_dir=str(directory),
            persistent_context=True,
            env=env,
        ) as context:
            yield context
    except (Error, OSError, RuntimeError, asyncio.TimeoutError):
        raise CookieStoreError("Could not access the profile cookies") from None


async def _read_cookies(directory: Path, os_type: str) -> list[dict]:
    """Read persistent, unexpired cookies from a local browser profile."""
    async with _cookie_context(directory, os_type) as context:
        now = time()
        return [
            cookie
            for cookie in await context.cookies()
            if cookie["expires"] > now
        ]


def export_cookies(
    directory: Path, os_type: str, domains: list[str]
) -> list[dict]:
    """Export persistent cookies, optionally filtered by domain."""
    if not (directory / "cookies.sqlite").is_file():
        return []
    cookies = asyncio.run(_read_cookies(directory, os_type))
    if not domains:
        return cookies
    allowed = tuple(domain.lower().strip(".") for domain in domains)
    return [
        cookie
        for cookie in cookies
        if _domain_matches(cookie["domain"], allowed)
    ]


def _domain_matches(domain: str, allowed: tuple[str, ...]) -> bool:
    """Match complete domain labels."""
    host = domain.lower().strip(".")
    return any(host == item or host.endswith(f".{item}") for item in allowed)


async def _write_cookies(
    directory: Path, os_type: str, cookies: list[dict]
) -> None:
    """Write the selected cookies and let the browser flush them on close."""
    async with _cookie_context(directory, os_type) as context:
        await context.add_cookies(cookies)


def import_cookies(directory: Path, os_type: str, cookies: list[dict]) -> None:
    """Merge persistent cookies into the stopped profile."""
    asyncio.run(_write_cookies(directory, os_type, cookies))
