class ProfileNotFound(Exception):
    """A stored profile could not be found."""


class ProfileAlreadyExists(Exception):
    """A profile name is already in use."""


class ProfileInUse(Exception):
    """A running browser still uses the profile."""


class InvalidProfileArchive(Exception):
    """A ZIP cannot be imported as a browser profile."""


class ArchiveStorageFull(Exception):
    """The archive operation ran out of disk space."""


class ProfileCleanupError(Exception):
    """The profile or its browser files could not be removed."""
