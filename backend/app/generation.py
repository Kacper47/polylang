"""Calling the model: timeout, one retry on invalid output, one top-up when items are missing."""

import asyncio
import logging
import time
from dataclasses import dataclass
from enum import StrEnum

from app.errors import ErrorCode
from app.languages import get_language
from app.llm.base import LlmProvider, LlmProviderError
from app.llm.prompt import build_prompt
from app.processing import InvalidOutputError, Word, dedupe_key, merge_unique, process
from app.schemas import GenerateRequest

logger = logging.getLogger(__name__)

MAX_ATTEMPTS_PER_CALL = 2  # first try + one retry on invalid JSON
TOP_UP_EXTRA = 2  # ask for a few more than missing; the surplus is trimmed


class CallStatus(StrEnum):
    OK = "ok"
    INVALID_OUTPUT = "invalid_output"
    TIMEOUT = "timeout"
    PROVIDER_ERROR = "provider_error"


@dataclass(frozen=True)
class CallRecord:
    """One model call; every record ends up in the `generations` table."""

    provider: str
    model: str
    status: CallStatus
    input_tokens: int
    output_tokens: int
    duration_ms: int


class GenerationError(Exception):
    def __init__(self, code: ErrorCode):
        super().__init__(code)
        self.code = code


async def generate_words(
    provider: LlmProvider,
    request: GenerateRequest,
    timeout_seconds: float,
    calls: list[CallRecord],
    *,
    count: int | None = None,
    exclude: list[str] | None = None,
) -> list[Word]:
    """Return between 1 and `count` (default `request.count`) unique words.

    `exclude` lists terms the set already has (when adding more); they are sent
    to the model and filtered out of its answer.
    `calls` is filled with a record of every model call, also when this raises,
    so the caller can log costs of failed generations.
    """
    wanted = count or request.count
    known = list(exclude or [])
    known_keys = {dedupe_key(term) for term in known}
    needs_translit = get_language(request.learn_language).needs_transliteration

    async def call_model(count: int, exclude: list[str]) -> list[Word]:
        prompt = build_prompt(request, count, exclude)
        for _ in range(MAX_ATTEMPTS_PER_CALL):
            started = time.monotonic()

            def record(status: CallStatus, tokens_in: int = 0, tokens_out: int = 0, t0: float = started):
                elapsed = int((time.monotonic() - t0) * 1000)
                calls.append(
                    CallRecord(provider.name, provider.model, status, tokens_in, tokens_out, elapsed)
                )

            try:
                response = await asyncio.wait_for(provider.generate(prompt), timeout_seconds)
            except TimeoutError:
                record(CallStatus.TIMEOUT)
                raise GenerationError(ErrorCode.LLM_TIMEOUT) from None
            except LlmProviderError as exc:
                logger.warning("LLM provider error: %s", exc)
                record(CallStatus.PROVIDER_ERROR)
                raise GenerationError(ErrorCode.LLM_UNAVAILABLE) from None

            try:
                words = process(response.text, needs_translit)
            except InvalidOutputError as exc:
                logger.warning("Invalid LLM output: %s", exc)
                record(CallStatus.INVALID_OUTPUT, response.input_tokens, response.output_tokens)
                continue
            record(CallStatus.OK, response.input_tokens, response.output_tokens)
            return words
        raise GenerationError(ErrorCode.LLM_INVALID_OUTPUT)

    def fresh(items: list[Word]) -> list[Word]:
        return [w for w in items if dedupe_key(w.term) not in known_keys]

    words = fresh(await call_model(wanted, known))

    missing = wanted - len(words)
    if missing > 0:
        try:
            extra = await call_model(missing + TOP_UP_EXTRA, known + [w.term for w in words])
            words = merge_unique(words, fresh(extra))
        except GenerationError:
            if not words:
                raise  # nothing usable at all
            # otherwise return fewer words rather than nothing

    if not words:
        raise GenerationError(ErrorCode.LLM_INVALID_OUTPUT)
    return words[:wanted]
