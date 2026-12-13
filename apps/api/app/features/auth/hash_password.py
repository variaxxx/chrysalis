from getpass import GetPassWarning, getpass
from hmac import compare_digest
from sys import stderr
from warnings import catch_warnings, simplefilter

from argon2 import PasswordHasher


def main() -> int:
    """Read and confirm a password, then print its Argon2id hash."""
    try:
        with catch_warnings():
            simplefilter("error", GetPassWarning)
            password = getpass("Password: ")
            confirmation = getpass("Confirm password: ")
    except GetPassWarning:
        print("A terminal with hidden input is required.", file=stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nPassword entry cancelled.", file=stderr)
        return 1
    if not 1 <= len(password) <= 1024:
        print("Password must contain 1–1024 characters.", file=stderr)
        return 1
    if not compare_digest(password.encode(), confirmation.encode()):
        print("Passwords do not match.", file=stderr)
        return 1
    print(PasswordHasher().hash(password))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
