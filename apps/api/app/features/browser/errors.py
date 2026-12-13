class UnsupportedBrowserEngine(ValueError):
    """The launcher cannot run the profile's engine."""


class BrowserSessionLimit(RuntimeError):
    """All configured TigerVNC slots are in use."""
