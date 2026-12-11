"""Запросы к таблице users. Блок авторизации дополняет этот файл."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from dayahead.service.db.models import User


def get_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def create(db: Session, username: str, hashed_password: str) -> User:
    user = User(username=username, hashed_password=hashed_password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
