import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app import repository
from app.api.deps import Settings, client_ip, get_limiter, get_provider, get_session, get_settings
from app.errors import ApiError, ErrorCode
from app.generation import CallRecord, GenerationError, generate_words
from app.llm.base import LlmProvider
from app.models import VocabularySet
from app.ratelimit import SlidingWindowLimiter
from app.schemas import SET_MAX_WORDS, AppendRequest, ErrorOut, GenerateRequest, SetOut, WordOut

router = APIRouter(prefix="/api/sets", tags=["sets"])

_ERROR_STATUS = {
    ErrorCode.LLM_TIMEOUT: status.HTTP_504_GATEWAY_TIMEOUT,
    ErrorCode.LLM_UNAVAILABLE: status.HTTP_502_BAD_GATEWAY,
    ErrorCode.LLM_INVALID_OUTPUT: status.HTTP_502_BAD_GATEWAY,
}

Session = Annotated[AsyncSession, Depends(get_session)]


def to_out(vocab_set: VocabularySet) -> SetOut:
    return SetOut(
        id=vocab_set.id,
        learn_language=vocab_set.learn_language,
        translation_language=vocab_set.translation_language,
        context=vocab_set.context,
        kind=vocab_set.kind,
        demo=vocab_set.demo,
        created_at=vocab_set.created_at,
        words=[
            WordOut(
                position=w.position,
                term=w.term,
                translation=w.translation,
                transliteration=w.transliteration,
            )
            for w in vocab_set.words
        ],
    )


async def check_limits(request: Request, session: AsyncSession, limiter, settings: Settings) -> None:
    retry_after = limiter.hit(client_ip(request))
    if retry_after is not None:
        raise ApiError(ErrorCode.RATE_LIMITED, 429, {"Retry-After": str(retry_after)})
    if await repository.count_calls_today(session) >= settings.daily_generation_limit:
        raise ApiError(ErrorCode.DAILY_LIMIT_REACHED, 429)
    await session.commit()  # release the DB connection while waiting for the model


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={code: {"model": ErrorOut} for code in (422, 429, 502, 504)},
)
async def create_set(
    body: GenerateRequest,
    request: Request,
    session: Session,
    provider: Annotated[LlmProvider, Depends(get_provider)],
    limiter: Annotated[SlidingWindowLimiter, Depends(get_limiter)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SetOut:
    await check_limits(request, session, limiter, settings)

    calls: list[CallRecord] = []
    try:
        words = await generate_words(provider, body, settings.llm_timeout_seconds, calls)
    except GenerationError as exc:
        await repository.save_failed_calls(session, calls, settings)
        raise ApiError(exc.code, _ERROR_STATUS[exc.code]) from None

    demo = provider.name == "mock"
    vocab_set = await repository.save_set(session, body, words, calls, settings, demo=demo)
    return to_out(vocab_set)


@router.post(
    "/{set_id}/words",
    responses={code: {"model": ErrorOut} for code in (404, 409, 422, 429, 502, 504)},
)
async def add_words(
    set_id: str,
    body: AppendRequest,
    request: Request,
    session: Session,
    provider: Annotated[LlmProvider, Depends(get_provider)],
    limiter: Annotated[SlidingWindowLimiter, Depends(get_limiter)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SetOut:
    """Generate more words for the same languages, context and type, up to SET_MAX_WORDS."""
    vocab_set = await _load(session, set_id)
    room = SET_MAX_WORDS - len(vocab_set.words)
    if room <= 0:
        raise ApiError(ErrorCode.SET_FULL, 409)
    # The stored values passed validation when the set was created.
    spec = GenerateRequest.model_construct(
        learn_language=vocab_set.learn_language,
        translation_language=vocab_set.translation_language,
        context=vocab_set.context,
        kind=vocab_set.kind,
        count=body.count,
    )
    existing = [w.term for w in vocab_set.words]
    await check_limits(request, session, limiter, settings)

    calls: list[CallRecord] = []
    try:
        words = await generate_words(
            provider,
            spec,
            settings.llm_timeout_seconds,
            calls,
            count=min(body.count, room),
            exclude=existing,
        )
    except GenerationError as exc:
        await repository.save_failed_calls(session, calls, settings)
        raise ApiError(exc.code, _ERROR_STATUS[exc.code]) from None

    updated = await repository.append_words(session, vocab_set.id, words, calls, settings, SET_MAX_WORDS)
    return to_out(updated)


async def _load(session: AsyncSession, set_id: str) -> VocabularySet:
    try:
        parsed = uuid.UUID(set_id)
    except ValueError:
        raise ApiError(ErrorCode.NOT_FOUND, 404) from None
    vocab_set = await repository.get_set(session, parsed)
    if vocab_set is None:
        raise ApiError(ErrorCode.NOT_FOUND, 404)
    return vocab_set


@router.get("/{set_id}", responses={404: {"model": ErrorOut}})
async def read_set(set_id: str, session: Session) -> SetOut:
    return to_out(await _load(session, set_id))
