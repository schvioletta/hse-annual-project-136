"""Хеширование паролей (Argon2 через pwdlib) и JWT-токены (PyJWT)."""

from datetime import UTC
from datetime import datetime
from datetime import timedelta

import jwt
from pwdlib import PasswordHash

from service.config import Settings

# Argon2; соль и параметры хранятся в самой строке хеша
_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Хеш пароля для users.hashed_password. Соль случайная: хеши одного пароля разные."""
    return _hasher.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Совпадает ли пароль с хешем из базы."""
    return _hasher.verify(plain, hashed)


def create_access_token(username: str, settings: Settings) -> str:
    """JWT с полями sub (имя пользователя) и exp (срок действия, UTC)."""
    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": username, "exp": expire}
    return jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str, settings: Settings) -> str | None:
    """Имя пользователя из токена или None, если подпись, срок или формат неверны."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.InvalidTokenError:
        return None
    username = payload.get("sub")
    return username if isinstance(username, str) else None
