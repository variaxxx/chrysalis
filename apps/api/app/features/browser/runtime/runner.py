import asyncio
import contextlib
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path
from shutil import rmtree

from camoufox.async_api import AsyncCamoufox
from camoufox.fingerprints import Screen
from camoufox.virtdisplay import VirtualDisplay
from playwright.async_api import Error as PlaywrightError

from ....core.config import BrowserSettings
from ...proxies.model import ProxyConfig
from ..helpers import session
from ..helpers.fingerprint import load_or_create
from . import display as xvfb
from .data_lock import lock_browser_data
from .protocol import (
    BROWSER_STARTED,
    DISPLAY_UNAVAILABLE,
    PROXY_UNREACHABLE,
    WorkerLaunchRequest,
)
from .proxy_bridge import ProxyBridge
from .xvnc import HEIGHT, WIDTH, WINDOW_MARGIN, DisplayUnavailable, XvncDisplay

_shutdown = asyncio.Event()

# Keep a recent tab snapshot in case the worker exits unexpectedly.
TAB_SNAPSHOT_SECONDS = 2.0


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _safe_print(message: str) -> None:
    try:
        print(message, flush=True)
    except UnicodeEncodeError:
        fallback = (message + "\n").encode("utf-8", errors="replace")
        sys.stdout.buffer.write(fallback)
        sys.stdout.flush()


def _compact_error(exc: Exception, limit: int = 700) -> str:
    text = " ".join(str(exc).split())
    if "Call log:" in text:
        text = text.split("Call log:", 1)[0].strip()
    if len(text) > limit:
        return text[:limit] + "..."
    return text


def _setup_signals(loop: asyncio.AbstractEventLoop) -> None:
    try:
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, _shutdown.set)
    except NotImplementedError:
        pass


def _open_urls(context: object) -> list[str]:
    return [p.url for p in context.pages if not p.is_closed()]


async def restore_tabs(context: object, urls: list[str]) -> int:
    """Reopen saved tabs in the blank tab and any additional tabs needed.

    Waits only for navigation to commit, so a slow site does not hold up the
    launch; a tab that fails to load stays open on whatever it reached.
    """
    if not urls:
        return 0
    first = context.pages[0] if context.pages else await context.new_page()
    pages = [first] + [await context.new_page() for _ in urls[1:]]

    async def go(page: object, url: str) -> None:
        try:
            await page.goto(url, wait_until="commit", timeout=15_000)
        except PlaywrightError as e:
            _safe_print(
                f"Could not restore tab {url}: {_compact_error(e, 120)}"
            )

    await asyncio.gather(*(go(p, u) for p, u in zip(pages, urls, strict=True)))
    await pages[0].bring_to_front()
    return len(urls)


async def snapshot_tabs(
    context: object, profile_dir: str, stop: asyncio.Event
) -> None:
    """Save the open tabs whenever they change, until `stop` is set."""
    last: list[str] = []
    while not stop.is_set():
        # asyncio.TimeoutError, not the builtin: they only became one in 3.11.
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=TAB_SNAPSHOT_SECONDS)
        if stop.is_set():
            # The last tab closing ends the session; keep the previous snapshot
            # instead of saving the now-empty window.
            return
        urls = session.restorable(_open_urls(context))
        if urls and urls != last and session.save(profile_dir, urls):
            last = urls


def geo_overrides(timezone: str, locale: str) -> dict:
    """Pin explicit timezone and locale while GeoIP still supplies location."""
    options: dict = {}
    if timezone:
        options["config"] = {"timezone": timezone}
    if locale:
        options["locale"] = locale
    return options


def exit_ip(proxy_url: str | None, proxy_address: str | None) -> str:
    """Look up the connection's public IP through the configured proxy."""
    from camoufox.exceptions import InvalidIP
    from camoufox.ip import public_ip

    if proxy_url is None:
        return public_ip()
    try:
        return public_ip(proxy_url)
    except InvalidIP as error:
        raise ProxyUnreachable(
            f"no internet connection through proxy {proxy_address}"
        ) from error


class ProxyUnreachable(RuntimeError):
    pass


def stable_locale(profile_dir: str, ip: str) -> str:
    """Reuse the profile's locale while the exit IP stays in one country."""
    from camoufox.geolocation import get_geolocation

    from ..helpers.geo import remembered_locale

    locale = get_geolocation(ip).locale
    return remembered_locale(profile_dir, locale.region, locale.as_string)


def pin_geoip_locale(locale: str) -> None:
    """Make Camoufox's GeoIP use the profile's pinned locale.

    Passing `locale=` is not enough: geoip still draws at random and fills the
    locale keys with setdefault, and `locale=` only overwrites the script when
    its own locale has one. Keeping zh-HK after a draw of en-Latn-HK would
    present zh-Latn-HK. This runner is one process per profile, so the patch
    only affects this launch.
    """
    from camoufox.locales import SELECTOR, normalize_locale

    pinned = normalize_locale(locale)
    SELECTOR.from_region = lambda region: pinned


async def run_browser(
    profile_name: str,
    proxy: ProxyConfig | None,
    os_type: str,
    timezone: str = "",
    locale: str = "",
    *,
    settings: BrowserSettings,
    directory: Path,
    remote_display: XvncDisplay | None,
) -> int:
    """Open the profile's persistent browser session."""
    profile_dir = str(directory)

    fingerprint = load_or_create(profile_dir, os_type)
    if remote_display is not None:
        # Let Openbox maximize the window without restoring desktop geometry.
        window = fingerprint.get("window", {})
        for key in (
            "outerWidth",
            "outerHeight",
            "innerWidth",
            "innerHeight",
            "screenX",
            "screenY",
        ):
            window.pop(key, None)

    launch_config = {
        "headless": settings.headless,
        "os": os_type,
        "fingerprint": fingerprint,
        "humanize": True,
        "block_images": False,
        "user_data_dir": profile_dir,
        "persistent_context": True,
        **geo_overrides(timezone, locale),
    }
    _safe_print(f"Starting browser for {profile_name}...")

    # Camoufox's own headless="virtual" starts Xvfb before it builds the launch
    # options and stops it only when the browser closes, so every failed launch
    # left an Xvfb behind. Own the display here and stop it however we exit; the
    # record lets the launcher stop it if this process is killed instead.
    display = None
    bridge = None
    try:
        # Public IP lookup can block on a slow upstream.
        if proxy is not None:
            bridge = await ProxyBridge(proxy).start()
            launch_config["proxy"] = {"server": bridge.url}
        ip = await asyncio.to_thread(
            exit_ip,
            bridge.url if bridge else None,
            proxy.address if proxy else None,
        )
        launch_config["geoip"] = ip
        if not locale:
            launch_config["locale"] = await asyncio.to_thread(
                stable_locale, profile_dir, ip
            )
        pin_geoip_locale(launch_config["locale"])
        if settings.headless == "virtual":
            await asyncio.to_thread(xvfb.sweep_stale)
            display = VirtualDisplay()
            launch_config["headless"] = False
            launch_config["virtual_display"] = display.get()
            xvfb.record(display.proc.pid, launch_config["virtual_display"])
        if remote_display is not None:
            try:
                env = await remote_display.start()
            except (
                OSError,
                subprocess.SubprocessError,
                asyncio.TimeoutError,
            ) as e:
                raise DisplayUnavailable("Could not start TigerVNC") from e
            # Treat TigerVNC as a bounded X11 monitor so Camoufox fits its
            # window even when a stored fingerprint describes a larger screen.
            launch_config.update(
                headless=False,
                env=env,
                screen=Screen(
                    max_width=WIDTH - WINDOW_MARGIN,
                    max_height=HEIGHT - WINDOW_MARGIN,
                ),
                no_viewport=True,
            )
        async with AsyncCamoufox(**launch_config) as context:
            if not context.pages:
                await context.new_page()
            if settings.restore_tabs:
                restored = await restore_tabs(
                    context, session.load(profile_dir)
                )
                if restored:
                    _safe_print(f"Restored {restored} tab(s)")

            close_event = asyncio.Event()

            def on_page_close(_page: object) -> None:
                # The session ends when the last tab closes, not the first one.
                if not [p for p in context.pages if not p.is_closed()]:
                    close_event.set()

            def watch(page: object) -> None:
                page.on("close", on_page_close)

            for page in context.pages:
                watch(page)
            context.on("page", watch)
            context.on("close", close_event.set)

            if remote_display is not None:
                await remote_display.check_socket()
            _safe_print(BROWSER_STARTED)

            snapshot_task = (
                asyncio.create_task(
                    snapshot_tabs(context, profile_dir, close_event)
                )
                if settings.restore_tabs
                else None
            )
            close_task = asyncio.create_task(close_event.wait())
            shutdown_task = asyncio.create_task(_shutdown.wait())

            wait_tasks = [close_task, shutdown_task]
            if remote_display is not None and remote_display.server is not None:
                wait_tasks.append(
                    asyncio.create_task(remote_display.server.wait())
                )
            try:
                await asyncio.wait(
                    wait_tasks, return_when=asyncio.FIRST_COMPLETED
                )
                if close_event.is_set():
                    _safe_print("BROWSER_CLOSED")
                elif settings.restore_tabs:
                    session.save(profile_dir, _open_urls(context))
                if remote_display is not None and not _shutdown.is_set():
                    await remote_display.check_socket()
            finally:
                if snapshot_task is not None:
                    wait_tasks.append(snapshot_task)
                for task in wait_tasks:
                    task.cancel()
                await asyncio.gather(*wait_tasks, return_exceptions=True)

            return 0

    except DisplayUnavailable as error:
        _safe_print(f"DISPLAY_FAILED: {_compact_error(error)}")
        _safe_print(DISPLAY_UNAVAILABLE)
        return 1
    except ProxyUnreachable:
        _safe_print(PROXY_UNREACHABLE)
        return 1
    except asyncio.CancelledError:
        _safe_print("LAUNCH_CANCELLED")
        return 1
    except Exception as e:  # noqa: BLE001 - report browser startup failures
        if remote_display is not None and remote_display.server is not None:
            try:
                await remote_display.check_socket()
            except DisplayUnavailable:
                _safe_print(DISPLAY_UNAVAILABLE)
        _safe_print(
            f"LAUNCH_FAILED: {type(e).__name__}: {_compact_error(e, 220)}"
        )
        return 1
    finally:
        try:
            if remote_display is not None:
                await remote_display.stop()
            if display:
                display.kill()
                xvfb.clear()
        finally:
            if bridge is not None:
                await bridge.stop()


async def _run_payload(payload: WorkerLaunchRequest) -> int:
    """Launch the browser from the worker bootstrap data."""
    profile = payload.profile
    settings = payload.settings
    directory = payload.xvnc_directory
    if settings.headless == "xvnc" and directory is None:
        _safe_print(DISPLAY_UNAVAILABLE)
        return 1
    remote_display = XvncDisplay(directory) if directory is not None else None
    with lock_browser_data(payload.profile_directory):
        return await run_browser(
            profile.name,
            payload.proxy,
            profile.os_type,
            profile.timezone or "",
            profile.locale or "",
            settings=settings,
            directory=payload.profile_directory,
            remote_display=remote_display,
        )


def _watch_parent(loop: asyncio.AbstractEventLoop, lost: asyncio.Event) -> None:
    """Detect EOF when the launcher exits or requests a stop."""
    try:
        while os.read(sys.stdin.fileno(), 1):
            pass
    except OSError:
        pass
    with contextlib.suppress(RuntimeError):
        loop.call_soon_threadsafe(lost.set)


async def _async_main() -> int:
    """Watch the parent's pipe while the browser is starting or running."""
    loop = asyncio.get_running_loop()
    _setup_signals(loop)
    header = sys.stdin.readline()
    if not header:
        return 1
    payload = WorkerLaunchRequest.model_validate_json(header)
    lost = asyncio.Event()
    threading.Thread(
        target=_watch_parent, args=(loop, lost), daemon=True
    ).start()
    parent_task = asyncio.create_task(lost.wait())
    browser_task = asyncio.create_task(_run_payload(payload))
    try:
        done, _ = await asyncio.wait(
            (parent_task, browser_task), return_when=asyncio.FIRST_COMPLETED
        )
        if parent_task in done and not browser_task.done():
            _shutdown.set()
            try:
                return await asyncio.wait_for(browser_task, timeout=7)
            finally:
                if payload.xvnc_directory is not None:
                    rmtree(payload.xvnc_directory, ignore_errors=True)
        return browser_task.result()
    finally:
        parent_task.cancel()
        await asyncio.gather(parent_task, return_exceptions=True)


if __name__ == "__main__":
    _configure_stdio()

    exit_code = 1
    try:
        exit_code = asyncio.run(_async_main())
    except KeyboardInterrupt:
        _safe_print("Interrupted by user")
        exit_code = 130

    sys.exit(exit_code)
