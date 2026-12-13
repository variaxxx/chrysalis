import asyncio
from dataclasses import dataclass
from http.client import HTTPException, HTTPSConnection
from ipaddress import ip_address
from math import isfinite
from time import perf_counter
from typing import Literal

from camoufox.geolocation import get_mmdb_path, load_geoip_config
from maxminddb import InvalidDatabaseError, open_database

from ...browser.runtime.proxy_bridge import ProxyBridge
from ..model import ProxyConfig

IP_SERVICE_HOST = "api.ipify.org"
CHECK_TIMEOUT = 8.0
CheckError = Literal["timeout", "proxy_unreachable", "invalid_response"]
GeoStatus = Literal["resolved", "unknown", "not_checked"]


@dataclass(frozen=True)
class ProxyGeo:
    """Describe the approximate location of the proxy's exit IP."""

    country_code: str | None
    timezone: str | None
    latitude: float | None
    longitude: float | None
    source: str


@dataclass(frozen=True)
class ProxyCheck:
    """Report connectivity and GeoIP as separate results."""

    ok: bool
    exit_ip: str | None
    latency_ms: int
    error_code: CheckError | None = None
    geo_status: GeoStatus = "not_checked"
    geo: ProxyGeo | None = None


async def check_proxy(proxy: ProxyConfig) -> ProxyCheck:
    """Probe the configured proxy and look up its IP in the cached database."""
    started = perf_counter()
    try:
        exit_ip = await asyncio.wait_for(_probe(proxy), timeout=CHECK_TIMEOUT)
    except (TimeoutError, asyncio.TimeoutError):
        return ProxyCheck(False, None, _elapsed_ms(started), "timeout")
    except (OSError, HTTPException):
        return ProxyCheck(
            False, None, _elapsed_ms(started), "proxy_unreachable"
        )
    except ValueError:
        return ProxyCheck(False, None, _elapsed_ms(started), "invalid_response")

    latency_ms = _elapsed_ms(started)
    geo = await asyncio.to_thread(_cached_geo, exit_ip)
    return ProxyCheck(
        True,
        exit_ip,
        latency_ms,
        geo_status="resolved" if geo is not None else "unknown",
        geo=geo,
    )


async def _probe(proxy: ProxyConfig) -> str:
    """Send a single HTTPS request through the regular upstream bridge."""
    bridge = ProxyBridge(proxy)
    await bridge.start()
    try:
        return await asyncio.to_thread(_read_ip, bridge.port)
    finally:
        await bridge.stop()


def _read_ip(port: int) -> str:
    """Read and validate the IP echo response through a TLS tunnel."""
    connection = HTTPSConnection("127.0.0.1", port, timeout=CHECK_TIMEOUT)
    try:
        connection.set_tunnel(IP_SERVICE_HOST, 443)
        connection.request("GET", "/", headers={"Host": IP_SERVICE_HOST})
        with connection.getresponse() as response:
            if response.status != 200:
                raise ValueError("IP endpoint returned an unexpected status")
            return str(ip_address(response.read(128).strip().decode("ascii")))
    finally:
        connection.close()


def _cached_geo(exit_ip: str) -> ProxyGeo | None:
    """Read Camoufox's selected MMDB without downloading or updating it."""
    try:
        config = load_geoip_config()
        family = "ipv6" if ":" in exit_ip else "ipv4"
        path = get_mmdb_path(family, config)
        with open_database(str(path)) as reader:
            record = reader.get(exit_ip)
        if not isinstance(record, dict):
            return None
        paths = config["paths"]
        country = _lookup(record, paths.get("iso_code"))
        zone = _lookup(record, paths.get("timezone"))
        latitude = _coordinate(_lookup(record, paths.get("latitude")), 90)
        longitude = _coordinate(_lookup(record, paths.get("longitude")), 180)
        country_code = country.upper() if isinstance(country, str) else None
        timezone = zone if isinstance(zone, str) else None
        if not any(
            value is not None
            for value in (country_code, timezone, latitude, longitude)
        ):
            return None
        return ProxyGeo(
            country_code, timezone, latitude, longitude, config["name"]
        )
    except (OSError, InvalidDatabaseError, KeyError, TypeError, ValueError):
        return None


def _lookup(record: dict, path: str | None) -> object:
    """Read a field described by Camoufox's database mapping."""
    value: object = record
    for part in path.split(".") if path else ():
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value if path else None


def _coordinate(value: object, limit: int) -> float | None:
    """Return a finite coordinate in its valid range."""
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    return number if isfinite(number) and abs(number) <= limit else None


def _elapsed_ms(started: float) -> int:
    """Return the elapsed probe time in milliseconds."""
    return round((perf_counter() - started) * 1000)
