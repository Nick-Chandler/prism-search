"""Generate strong, Postgres-safe passwords.

Run from the project root:
    python -m scripts.gen_password            # one 24-char password
    python -m scripts.gen_password 32         # one 32-char password
    python -m scripts.gen_password 32 5       # five 32-char passwords

The alphabet is the RFC 3986 "unreserved" set — letters, digits, and ``-._~`` —
so a password drops straight into a ``postgresql://user:PASS@host/db`` DSN, a
``.pgpass`` file, or a shell command with no escaping or percent-encoding. The
first character is always a letter (avoids a leading ``-`` being read as a flag).
At 24 chars that's ~145 bits of entropy.
"""

import secrets
import string
import sys

_SYMBOLS = "-._~"
ALPHABET = string.ascii_letters + string.digits + _SYMBOLS
_CLASSES = (string.ascii_lowercase, string.ascii_uppercase, string.digits, _SYMBOLS)
MIN_LENGTH = len(_CLASSES)


def generate(length: int = 24) -> str:
    """A random password of ``length`` chars, one guaranteed from each character class."""
    if length < MIN_LENGTH:
        raise ValueError(f"length must be at least {MIN_LENGTH}")
    while True:
        pw = secrets.choice(string.ascii_letters) + "".join(
            secrets.choice(ALPHABET) for _ in range(length - 1)
        )
        if all(any(c in cls for c in pw) for cls in _CLASSES):
            return pw


def _main() -> None:
    length = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    for _ in range(count):
        print(generate(length))


if __name__ == "__main__":
    _main()
