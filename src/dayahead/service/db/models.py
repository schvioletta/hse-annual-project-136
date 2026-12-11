"""Таблицы. Любое изменение здесь требует новой миграции Alembic (см. README)."""

from datetime import UTC
from datetime import datetime
from typing import Any

from sqlalchemy import JSON
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from dayahead.service.db.base import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Prediction(Base):
    """Один вызов POST /forward."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    model_name: Mapped[str] = mapped_column(String(64))
    model_version: Mapped[str] = mapped_column(String(32))
    # первый и последний час прогноза, UTC
    target_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    target_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    n_points: Mapped[int]
    # список {"timestamp": ..., "price_eur_mwh": ...}
    predictions: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    # время ответа, для квантилей в /stats
    duration_ms: Mapped[float]
