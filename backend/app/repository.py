"""Database reads and writes."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.generation import CallRecord
from app.models import Generation, VocabularySet, Word
from app.processing import Word as CleanWord
from app.schemas import GenerateRequest

_PER_MILLION = Decimal(1_000_000)


def estimate_cost(call: CallRecord, settings: Settings) -> Decimal:
    price_in = Decimal(str(settings.llm_price_input_per_mtok))
    price_out = Decimal(str(settings.llm_price_output_per_mtok))
    cost = (call.input_tokens * price_in + call.output_tokens * price_out) / _PER_MILLION
    return cost.quantize(Decimal("0.000001"))


def _generation_rows(calls: list[CallRecord], settings: Settings) -> list[Generation]:
    return [
        Generation(
            provider=c.provider,
            model=c.model,
            input_tokens=c.input_tokens,
            output_tokens=c.output_tokens,
            cost_usd=estimate_cost(c, settings),
            status=c.status,
            duration_ms=c.duration_ms,
        )
        for c in calls
    ]


async def save_set(
    session: AsyncSession,
    request: GenerateRequest,
    words: list[CleanWord],
    calls: list[CallRecord],
    settings: Settings,
    demo: bool = False,
) -> VocabularySet:
    vocab_set = VocabularySet(
        id=uuid.uuid4(),
        learn_language=request.learn_language,
        translation_language=request.translation_language,
        context=request.context,
        kind=request.kind,
        demo=demo,
        words=[
            Word(position=i, term=w.term, translation=w.translation, transliteration=w.transliteration)
            for i, w in enumerate(words, start=1)
        ],
    )
    session.add(vocab_set)
    await session.flush()  # insert the set before rows that reference it
    for row in _generation_rows(calls, settings):
        row.set_id = vocab_set.id
        session.add(row)
    await session.commit()
    await session.refresh(vocab_set, ["created_at"])
    return vocab_set


async def append_words(
    session: AsyncSession,
    set_id: uuid.UUID,
    words: list[CleanWord],
    calls: list[CallRecord],
    settings: Settings,
    max_words: int,
) -> VocabularySet:
    """Add words after the last position; the row lock serialises concurrent appends."""
    await session.execute(select(VocabularySet.id).where(VocabularySet.id == set_id).with_for_update())
    rows = (await session.execute(select(Word.position, Word.term).where(Word.set_id == set_id))).all()
    last = max((r.position for r in rows), default=0)
    taken = {r.term.casefold() for r in rows}
    fresh = [w for w in words if w.term.casefold() not in taken][: max(0, max_words - len(rows))]
    for offset, w in enumerate(fresh, start=1):
        session.add(
            Word(
                set_id=set_id,
                position=last + offset,
                term=w.term,
                translation=w.translation,
                transliteration=w.transliteration,
            )
        )
    for row in _generation_rows(calls, settings):
        row.set_id = set_id
        session.add(row)
    await session.commit()
    session.expunge_all()  # reload the set with its new words
    return await session.get(VocabularySet, set_id)


async def save_failed_calls(session: AsyncSession, calls: list[CallRecord], settings: Settings) -> None:
    session.add_all(_generation_rows(calls, settings))
    await session.commit()


async def get_set(session: AsyncSession, set_id: uuid.UUID) -> VocabularySet | None:
    return await session.get(VocabularySet, set_id)


async def count_calls_today(session: AsyncSession) -> int:
    midnight = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    query = select(func.count()).select_from(Generation).where(Generation.created_at >= midnight)
    return await session.scalar(query) or 0
