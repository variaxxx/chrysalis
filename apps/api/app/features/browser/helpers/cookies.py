import asyncio
import json
import subprocess
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from time import time

from camoufox.async_api import AsyncCamoufox
from playwright.async_api import BrowserContext, Error

from ..runtime import sandbox


class CookieStoreError(Exception):
    """The browser could not access the persistent cookie store."""


@asynccontextmanager
async def _cookie_context(
    directory: Path, os_type: str
) -> AsyncGenerator[BrowserContext, None]:
    """Open the stopped profile in an offline context for cookie access."""
    try:
        async with AsyncCamoufox(
            headless=True,
            offline=True,
            geoip=False,
            os=os_type,
            user_data_dir=str(directory),
            persistent_context=True,
            env=sandbox.worker_environment(),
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
    cookies = (
        _sandbox_cookies(directory, os_type)
        if sandbox.enabled()
        else asyncio.run(_read_cookies(directory, os_type))
    )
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
    if sandbox.enabled():
        _sandbox_cookies(directory, os_type, cookies)
    else:
        asyncio.run(_write_cookies(directory, os_type, cookies))


def _sandbox_cookies(
    directory: Path, os_type: str, entries: list[dict] | None = None
) -> list[dict]:
    """Run offline cookie operations in a disposable browser sandbox."""
    try:
        result = subprocess.run(
            sandbox.worker_command(
                "app.features.browser.helpers.cookies", directory
            ),
            input=json.dumps({"os": os_type, "entries": entries}),
            stdout=subprocess.PIPE,
            text=True,
            check=True,
            timeout=60,
            env=sandbox.worker_environment(),
        )
        return json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        raise CookieStoreError("Could not access the profile cookies") from None


def _main() -> None:
    """Exchange cookie data over the private worker pipe."""
    request = json.load(sys.stdin)
    entries = request["entries"]
    directory = sandbox.PROFILE_DIRECTORY
    if entries is None:
        result = asyncio.run(_read_cookies(directory, request["os"]))
    else:
        asyncio.run(_write_cookies(directory, request["os"], entries))
        result = []
    print(json.dumps(result))


if __name__ == "__main__":
    _main()
