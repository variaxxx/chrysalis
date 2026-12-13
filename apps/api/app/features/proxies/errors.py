class ProxyNotFound(Exception):
    """The selected proxy profile does not exist."""


class ProxyConflict(Exception):
    """The proxy name is taken or the proxy is still assigned."""


class InvalidProxyConfiguration(Exception):
    """The merged proxy settings are invalid."""
