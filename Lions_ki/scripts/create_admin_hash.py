"""Generate a bcrypt hash for the admin password.

Usage:
    python scripts/create_admin_hash.py
    python scripts/create_admin_hash.py "MyStrongPassword!"

The output is a single line: the bcrypt hash to copy into ADMIN_PASSWORD_HASH
in your .env file or Azure App Service Application Settings. The plaintext
password is never stored.
"""
from __future__ import annotations

import getpass
import sys

import bcrypt


def main() -> int:
    if len(sys.argv) > 1:
        password = sys.argv[1]
    else:
        password = getpass.getpass("Admin password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords do not match.", file=sys.stderr)
            return 1

    if len(password) < 12:
        print(
            "Warning: password is shorter than 12 characters. "
            "Use a stronger password for production.",
            file=sys.stderr,
        )

    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")
    print(hashed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
