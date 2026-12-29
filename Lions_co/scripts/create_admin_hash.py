from __future__ import annotations

import getpass

import bcrypt


def main() -> None:
    first = getpass.getpass("Enter the admin password to hash: ")
    second = getpass.getpass("Re-enter the admin password: ")

    if not first:
        raise SystemExit("Password cannot be empty.")
    if first != second:
        raise SystemExit("Passwords did not match.")

    password_hash = bcrypt.hashpw(first.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    print(password_hash)


if __name__ == "__main__":
    main()
