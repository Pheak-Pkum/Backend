"""Password hashing and signed tokens using only the standard library."""

import base64
import hashlib
import hmac
import json
import secrets
import time

from app.core.config import get_settings

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1

ACCESS = "access"
REFRESH = "refresh"


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P
    )
    return f"scrypt${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_text, digest_text = stored.split("$")
        if scheme != "scrypt":
            return False
        expected = _b64decode(digest_text)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=_b64decode(salt_text),
            n=_SCRYPT_N,
            r=_SCRYPT_R,
            p=_SCRYPT_P,
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def _sign(payload_part: str) -> str:
    key = get_settings().secret_key.encode("utf-8")
    return _b64encode(hmac.new(key, payload_part.encode("ascii"), hashlib.sha256).digest())


def create_token(user_id: int, kind: str) -> str:
    settings = get_settings()
    ttl_seconds = (
        settings.access_token_minutes * 60
        if kind == ACCESS
        else settings.refresh_token_days * 24 * 3600
    )
    payload = {"sub": user_id, "typ": kind, "exp": int(time.time()) + ttl_seconds}
    payload_part = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return f"{payload_part}.{_sign(payload_part)}"


def decode_token(token: str, kind: str) -> int | None:
    """Return the user id for a valid, unexpired token of the given kind."""
    try:
        payload_part, signature = token.split(".")
        if not hmac.compare_digest(_sign(payload_part), signature):
            return None
        payload = json.loads(_b64decode(payload_part))
    except (ValueError, TypeError):
        return None

    if payload.get("typ") != kind or payload.get("exp", 0) < time.time():
        return None
    user_id = payload.get("sub")
    return user_id if isinstance(user_id, int) else None
