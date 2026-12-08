import json
import os
import threading
from pathlib import Path
from tempfile import NamedTemporaryFile

from ..model import Profile


class ProfileRepository:
    """Keep the FoxProfile JSON format and serialize updates within one API process."""

    def __init__(self, path: Path) -> None:
        """Load profiles recorded by previous runs."""
        self._lock = threading.Lock()
        self._path = path
        self._profiles: dict[str, Profile] = {}
        if self._path.exists():
            saved = json.loads(self._path.read_text(encoding="utf-8"))
            for record in saved.values():
                profile = Profile(**record)
                self._profiles[profile.name] = profile

    def list(self) -> list[Profile]:
        """Return the stored profiles."""
        with self._lock:
            return list(self._profiles.values())

    def get(self, name: str) -> Profile | None:
        """Find a profile by its exact name."""
        with self._lock:
            return self._profiles.get(name)

    def add(self, profile: Profile) -> bool:
        """Create a profile if its name is unique across filesystem variants."""
        with self._lock:
            if any(
                name.casefold() == profile.name.casefold()
                for name in self._profiles
            ):
                return False
            profiles = {**self._profiles, profile.name: profile}
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temp = None
            try:
                with NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=self._path.parent,
                    delete=False,
                ) as stream:
                    temp = Path(stream.name)
                    json.dump(
                        {
                            name: item.to_dict()
                            for name, item in profiles.items()
                        },
                        stream,
                        indent=2,
                    )
                os.replace(temp, self._path)
            finally:
                if temp is not None:
                    temp.unlink(missing_ok=True)
            self._profiles = profiles
            return True
