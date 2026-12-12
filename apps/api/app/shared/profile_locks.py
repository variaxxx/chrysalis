from _thread import LockType
from threading import Lock
from uuid import UUID
from weakref import WeakValueDictionary


class ProfileLocks:
    """Share a lock for operations on the same profile."""

    def __init__(self) -> None:
        """Track profile locks while callers hold a reference."""
        self._guard = Lock()
        self._locks: WeakValueDictionary[UUID, LockType] = WeakValueDictionary()

    def for_profile(self, profile_id: UUID) -> LockType:
        """Return the same lock to concurrent callers for this profile."""
        with self._guard:
            lock = self._locks.get(profile_id)
            if lock is None:
                lock = Lock()
                self._locks[profile_id] = lock
            return lock
