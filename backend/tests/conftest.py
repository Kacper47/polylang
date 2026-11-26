import json
import os

# Tests use a real PostgreSQL (docker compose up -d db) with a separate database.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://polylang:polylang@localhost:5432/polylang_test"
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["LLM_PROVIDER"] = "mock"
os.environ["LLM_MOCK_DELAY_SECONDS"] = "0"
os.environ["RATE_LIMIT_PER_IP_PER_HOUR"] = "1000"
os.environ["DAILY_GENERATION_LIMIT"] = "1000"

import psycopg  # noqa: E402
import pytest  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from alembic import command  # noqa: E402
from app.llm.base import LlmProviderError, LlmResponse, Prompt  # noqa: E402
from app.main import app  # noqa: E402


def _create_test_database() -> None:
    url = make_url(TEST_DATABASE_URL)
    admin = url.set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    with psycopg.connect(admin, autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", [url.database]).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{url.database}"')


@pytest.fixture(scope="session")
def db_engine():
    _create_test_database()
    config = Config("alembic.ini")
    config.attributes["database_url"] = TEST_DATABASE_URL
    command.downgrade(config, "base")  # the migration itself is under test too
    command.upgrade(config, "head")
    engine = create_engine(TEST_DATABASE_URL)
    yield engine
    engine.dispose()


@pytest.fixture
def db(db_engine):
    """Sync connection for assertions; tables are emptied after each test."""
    with db_engine.connect() as conn:
        yield conn
    with db_engine.begin() as conn:
        conn.execute(text("TRUNCATE sets, words, generations RESTART IDENTITY CASCADE"))


@pytest.fixture
def client(db):
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def items_json(*terms: str, translit: str | None = None) -> str:
    return json.dumps(
        {"items": [{"term": t, "translation": f"tr-{t}", "transliteration": translit} for t in terms]}
    )


class ScriptedProvider:
    """Returns prepared answers in order. An answer can be a JSON string, an exception or "sleep"."""

    name = "scripted"
    model = "test"

    def __init__(self, *answers):
        self.answers = list(answers)
        self.prompts: list[Prompt] = []

    async def generate(self, prompt: Prompt) -> LlmResponse:
        import asyncio

        self.prompts.append(prompt)
        answer = self.answers.pop(0)
        if answer == "sleep":
            await asyncio.sleep(10)
        if isinstance(answer, Exception):
            raise answer
        return LlmResponse(answer, input_tokens=100, output_tokens=50)


@pytest.fixture
def scripted():
    return ScriptedProvider


__all__ = ["LlmProviderError", "ScriptedProvider", "items_json"]
