#!/usr/bin/env python3
"""Make the Hermes Webapp sign-in values for the vault (T-HERMES-12).

    uv run python scripts/webapp-auth-values.py

Run it in your own terminal (not through Claude). It prompts for the password twice
(nothing echoes) and prints three `export` lines to paste into `ansible-vault edit .env.local`:

    HERMES_DASHBOARD_BASIC_AUTH_USERNAME       the sign-in name
    HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH  scrypt hash; the password itself is never stored
    HERMES_DASHBOARD_BASIC_AUTH_SECRET         token-signing key, so sign-ins survive a restart

The hash format matches Hermes v1.0.0's plugins/dashboard_auth/basic.hash_password
(stdlib scrypt, n=2**14 r=8 p=1, 16-byte salt, 32-byte key): `scrypt$n$r$p$<salt_b64>$<dk_b64>`.
"""

import base64
import getpass
import hashlib
import secrets
import sys

N, R, P, DKLEN, SALT_BYTES = 2**14, 8, 1, 32, 16


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(SALT_BYTES)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P, dklen=DKLEN, maxmem=0)
    return f"scrypt${N}${R}${P}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def main() -> int:
    user = input("Webapp username: ").strip()
    if not user:
        print("username is empty", file=sys.stderr)
        return 1
    pw = getpass.getpass("Webapp password: ")
    if len(pw) < 12:
        print("use at least 12 characters", file=sys.stderr)
        return 1
    if getpass.getpass("Again: ") != pw:
        print("passwords differ", file=sys.stderr)
        return 1
    print("\n# Paste into `ansible-vault edit .env.local`:")
    print(f'export HERMES_DASHBOARD_BASIC_AUTH_USERNAME="{user}"')
    print(f'export HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH="{hash_password(pw)}"')
    print(f'export HERMES_DASHBOARD_BASIC_AUTH_SECRET="{secrets.token_urlsafe(32)}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
