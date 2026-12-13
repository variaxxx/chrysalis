"""Clean up browser files left behind by archived profiles."""

import argparse

from dishka import make_container

from ...core.providers import CoreProvider
from .errors import ProfileCleanupError, ProfileInUse, ProfileNotFound
from .providers import ProfilesProvider
from .services.profiles import ProfileService


def main() -> int:
    """Preview or apply pending browser data cleanup."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply", action="store_true", help="Delete browser files"
    )
    args = parser.parse_args()
    container = make_container(CoreProvider(), ProfilesProvider())
    try:
        profiles = container.get(ProfileService)
        pending = profiles.pending_purges()
        failed = 0
        for profile_id, name in pending:
            print(f"{profile_id}  {name}")
            if args.apply:
                try:
                    profiles.delete(profile_id)
                except (
                    ProfileCleanupError,
                    ProfileInUse,
                    ProfileNotFound,
                ) as error:
                    print(f"  {error}")
                    failed += 1
        if args.apply:
            print(f"Cleaned up: {len(pending) - failed}. Failed: {failed}.")
        else:
            print(
                f"Pending: {len(pending)}. Use --apply to delete browser files."
            )
        return int(failed > 0)
    finally:
        container.close()


if __name__ == "__main__":
    raise SystemExit(main())
