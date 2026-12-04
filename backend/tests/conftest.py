import os
from collections.abc import Iterator

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["LLM_PROVIDER"] = "fake"
os.environ["ATS_PROVIDER"] = "mock"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402
from sqlmodel import Session, SQLModel, create_engine  # noqa: E402

from app.api.deps import get_llm  # noqa: E402
from app.db import get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.services.llm import FakeLLMClient, LLMClient  # noqa: E402


@pytest.fixture()
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def client_factory(engine):
    def _factory(llm: LLMClient | None = None) -> TestClient:
        def _session_override() -> Iterator[Session]:
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_session] = _session_override
        app.dependency_overrides[get_llm] = lambda: llm or FakeLLMClient()
        return TestClient(app)

    yield _factory
    app.dependency_overrides.clear()


@pytest.fixture()
def client(client_factory) -> Iterator[TestClient]:
    with client_factory() as test_client:
        yield test_client
