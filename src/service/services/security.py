"""Хеширование паролей и JWT-токены.

Блок авторизации добавляет сюда:
  hash_password / verify_password  — Argon2 через pwdlib
  create_access_token              — JWT HS256: sub=username, срок из настроек
  decode_access_token              — проверка подписи и срока; username или None
"""

from datetime import UTC
from datetime import datetime
from datetime import timedelta

import jwt
from pwdlib import PasswordHash

from service.config import Settings

# Один объект хешера на весь процесс. recommended() отдаёт Argon2 — современный
# стандарт: стойкий к подбору, с настраиваемым временем и памятью, без соли вручную
# (pwdlib генерирует её сам и хранит вместе с хешем). Хеш, созданный этим объектом,
# проверяется этим же объектом: в строку хеша зашиты все параметры.
_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Хеширует пароль для хранения в базе.

    Соль генерируется автоматически и попадает в саму строку хеша,
    поэтому вызов с одним и тем же паролем каждый раз даёт разный хеш —
    это норма, сравнение идёт через verify_password, а не через ==.
    """
    return _hasher.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Проверяет, совпадает ли пароль с хешем из базы.

    Возвращает True/False, а не бросает исключение: неверный пароль —
    это ожидаемая ситуация при логине, а не ошибка.
    """
    return _hasher.verify(plain, hashed)


def create_access_token(username: str, settings: Settings) -> str:
    """Создаёт JWT-токен доступа.

    Полезная нагрузка:
      sub — имя пользователя (стандартное имя поля для субъекта токена);
      exp — срок действия, сейчас + ACCESS_TOKEN_EXPIRE_MINUTES из настроек.

    Подписывается секретом из настроек алгоритмом из настроек (по умолчанию
    HS256 — HMAC-SHA256): токен нельзя подделать, не зная секрета.
    """
    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": username, "exp": expire}
    return jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),  # SecretStr: секрет не попадёт в логи
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str, settings: Settings) -> str | None:
    """Декодирует и проверяет токен, возвращает имя пользователя или None.

    Проверяет подпись (токен создан именно нашим сервисом), срок действия exp
    и целостность полезной нагрузки. Возвращает None в любом случае ошибки:
    неверная подпись, истёкший срок, испорченный формат. Логика маршрутов
    одинакова для всех этих ситуаций — просто 401, поэтому объединяем их.
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],  # список: защита от подмены алгоритма
        )
    except jwt.InvalidTokenError:
        # Родительский класс всех ошибок PyJWT: подпись, срок, формат — всё сюда
        return None
    # sub обязан быть строкой; если там что-то иное — токен испорчен, это тоже None
    username = payload.get("sub")
    return username if isinstance(username, str) else None
