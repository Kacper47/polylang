from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_provider, get_session
from app.languages import ENABLED, LANGUAGES
from app.llm.base import LlmProvider
from app.schemas import LanguageOut, MetaOut

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/languages")
def list_languages() -> list[LanguageOut]:
    return [
        LanguageOut(
            code=lang.code, flag=lang.flag, tts=lang.tts, script=lang.script, enabled=lang.code in ENABLED
        )
        for lang in LANGUAGES.values()
    ]


@router.get("/meta")
def meta(provider: Annotated[LlmProvider, Depends(get_provider)]) -> MetaOut:
    return MetaOut(provider=provider.name, demo_mode=provider.name == "mock")


@router.get("/health")
async def health(session: Annotated[AsyncSession, Depends(get_session)]) -> dict[str, str]:
    await session.execute(text("SELECT 1"))  # fails (500) when the database is unreachable
    return {"status": "ok"}
