"""Tables. A future `users` table only needs a nullable `sets.user_id` foreign key."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class VocabularySet(Base):
    __tablename__ = "sets"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    learn_language: Mapped[str] = mapped_column(String(10))
    translation_language: Mapped[str] = mapped_column(String(10))
    context: Mapped[str] = mapped_column(String(100))
    kind: Mapped[str] = mapped_column(String(16))
    demo: Mapped[bool] = mapped_column(default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    words: Mapped[list["Word"]] = relationship(
        back_populates="set", order_by="Word.position", cascade="all, delete-orphan", lazy="selectin"
    )


class Word(Base):
    __tablename__ = "words"

    set_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sets.id", ondelete="CASCADE"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    term: Mapped[str] = mapped_column(String(150))
    translation: Mapped[str] = mapped_column(String(150))
    transliteration: Mapped[str | None] = mapped_column(String(150))

    set: Mapped[VocabularySet] = relationship(back_populates="words")


class Generation(Base):
    """One row per model call, also failed ones (then set_id is NULL)."""

    __tablename__ = "generations"
    __table_args__ = (Index("ix_generations_created_at", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(32))
    model: Mapped[str] = mapped_column(String(64))
    input_tokens: Mapped[int]
    output_tokens: Mapped[int]
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    status: Mapped[str] = mapped_column(String(16))
    duration_ms: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    set_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sets.id", ondelete="SET NULL"), index=True)
