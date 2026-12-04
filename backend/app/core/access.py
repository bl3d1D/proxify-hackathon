"""Per-profile access keys.

The browser keeps the raw key. The database keeps only a SHA-256 hash, so a
copy of the database is not enough to open a profile. A wrong key is treated
as a missing profile. That way guessing an id does not reveal that someone
else exists.
"""

import hashlib
import hmac
import secrets


def new_owner_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, hash_owner_token(token)


def hash_owner_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def token_matches(token: str, token_hash: str) -> bool:
    if not token_hash:
        return False
    return hmac.compare_digest(hash_owner_token(token), token_hash)
