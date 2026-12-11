"""Пароли и JWT. Блок авторизации: реализовать четыре функции ниже.

Образец: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
Библиотеки уже установлены: pwdlib (хеш паролей) и PyJWT (токены).
Секрет и срок жизни токена брать из Settings (config.py), в коде их не писать.
"""

from dayahead.service.config import Settings


def hash_password(password: str) -> str:
    """Хеш пароля для записи в users.hashed_password.

    pwdlib: PasswordHash.recommended().hash(password)
    """
    raise NotImplementedError


def verify_password(password: str, hashed_password: str) -> bool:
    """Совпадает ли пароль с хешем из базы.

    pwdlib: PasswordHash.recommended().verify(password, hashed_password)
    """
    raise NotImplementedError


def create_access_token(username: str, settings: Settings) -> str:
    """JWT с полями sub (имя пользователя) и exp (время истечения, UTC).

    jwt.encode(payload, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm)
    Срок жизни: settings.access_token_expire_minutes.
    """
    raise NotImplementedError


def decode_access_token(token: str, settings: Settings) -> str | None:
    """Имя пользователя из токена или None, если токен неверный или просрочен.

    jwt.decode(token, секрет, algorithms=[settings.jwt_algorithm]);
    ошибки jwt.InvalidTokenError перехватить и вернуть None.
    """
    raise NotImplementedError
