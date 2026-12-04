"""Signed login tokens.

The token says which account is calling. It is not a password, and it cannot
be used to open a different account's profile.
"""

from datetime import UTC, datetime, timedelta

import jwt

from app.core.exceptions import NotAuthenticated


def issue_access_token(user_id: int, secret: str, ttl_hours: int) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(hours=ttl_hours),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def read_user_id(token: str, secret: str) -> int:
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        raise NotAuthenticated() from exc
