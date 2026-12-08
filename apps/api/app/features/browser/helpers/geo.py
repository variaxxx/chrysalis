"""Persist the locale selected for a browser profile."""

import json
import re
from pathlib import Path

GEO_LOCALE_FILE = "geo_locale.json"
_LOCALE = re.compile(r"^[a-z]{2,3}(-[A-Z][a-z]{3})?(-[A-Z]{2}|-\d{3})?$")


def kept_locale(profile_dir: str | Path, country: str | None) -> str | None:
    """The locale the profile keeps for `country`, if it has been there before."""
    if not country:
        return None
    try:
        saved = json.loads(
            (Path(profile_dir) / GEO_LOCALE_FILE).read_text(encoding="utf-8")
        )
        locale = saved.get("locale")
        if (
            saved.get("country") == country
            and isinstance(locale, str)
            and _LOCALE.match(locale)
        ):
            return locale
    except (OSError, ValueError, AttributeError):
        pass
    return None


def remembered_locale(
    profile_dir: str | Path, country: str | None, locale: str
) -> str:
    """The locale the profile showed before in `country`, else `locale` (then remembered).

    Camoufox's GeoIP picks the language for a country at random, weighted by how
    many people speak it, on every lookup: the same profile would come back as
    en-US one day and es-US the next. The first pick is kept until the exit IP
    moves to another country.
    """
    if not country:
        return locale
    kept = kept_locale(profile_dir, country)
    if kept:
        return kept
    path = Path(profile_dir) / GEO_LOCALE_FILE
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"country": country, "locale": locale}), encoding="utf-8"
        )
        tmp.replace(path)
    except OSError:
        pass
    return locale


_REMOTE_DNS_SCHEMES = {"socks5": "socks5h", "socks4": "socks4a"}


def requests_proxy_url(proxy: str | None) -> str | None:
    """The profile's proxy as a requests URL whose DNS lookups go through the proxy."""
    from ....shared.proxy import parse_proxy

    cfg = parse_proxy(proxy or "")
    if not cfg:
        return None
    from camoufox.ip import Proxy

    url = Proxy(**cfg).as_string()
    scheme, sep, rest = url.partition("://")
    return f"{_REMOTE_DNS_SCHEMES.get(scheme.lower(), scheme)}{sep}{rest}"
