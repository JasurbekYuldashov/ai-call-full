"""Auth: parol hash, JWT issue/verify."""
from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import get_settings

settings = get_settings()
_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return _pwd.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return _pwd.verify(password, hashed)


def create_access_token(subject: str | int, extra: dict[str, Any] | None = None) -> str:
    return _create_token(
        subject=subject,
        expires=timedelta(minutes=settings.app_access_token_expire_min),
        token_type="access",
        extra=extra or {},
    )


def create_refresh_token(subject: str | int) -> str:
    return _create_token(
        subject=subject,
        expires=timedelta(days=settings.app_refresh_token_expire_days),
        token_type="refresh",
        extra={},
    )


def _create_token(
    subject: str | int,
    expires: timedelta,
    token_type: str,
    extra: dict[str, Any],
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": int(now.timestamp()),
        "exp": int((now + expires).timestamp()),
        "type": token_type,
        **extra,
    }
    return jwt.encode(
        payload,
        settings.app_secret_key.get_secret_value(),
        algorithm=settings.app_jwt_algorithm,
    )


def decode_token(token: str) -> dict[str, Any]:
    """JWT'ni dekod qiladi va payload qaytaradi. Xato → JWTError."""
    return jwt.decode(
        token,
        settings.app_secret_key.get_secret_value(),
        algorithms=[settings.app_jwt_algorithm],
    )


__all__ = [
    "JWTError",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "hash_password",
    "verify_password",
]
