from enum import Enum
from zoneinfo import available_timezones

from camoufox.exceptions import LocaleError
from camoufox.locales import get_unicode_info, normalize_locale


def _locale_codes() -> list[str]:
    """Build the locale catalog from Camoufox's territory data."""
    candidates = {"en-001", "en-150", "es-419"}
    for territory in get_unicode_info().findall("territory"):
        region = territory.attrib["type"]
        for language in territory.findall("languagePopulation"):
            code = language.attrib["type"].replace("_", "-")
            candidates.add(f"{code}-{region}")
            candidates.add(f"{code.split('-', 1)[0]}-{region}")

    supported = []
    for code in sorted(candidates):
        try:
            normalize_locale(code)
        except (LocaleError, ValueError):
            continue
        supported.append(code)
    return supported


ProfileTimezone = Enum(
    "ProfileTimezone",
    {name: name for name in sorted(available_timezones())},
    type=str,
)
ProfileLocale = Enum(
    "ProfileLocale", {code: code for code in _locale_codes()}, type=str
)

LOCALES_BY_CODE = {entry.value.casefold(): entry for entry in ProfileLocale}
