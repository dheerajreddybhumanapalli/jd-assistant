import pytest

from app.services.llm import LLMOutputError
from app.services.openai_client import OpenAIClient


class _Message:
    def __init__(self, content: str) -> None:
        self.content = content


class _Choice:
    def __init__(self, content: str) -> None:
        self.message = _Message(content)


class _Response:
    def __init__(self, content: str) -> None:
        self.choices = [_Choice(content)]


class _Completions:
    def __init__(self) -> None:
        self.kwargs: dict | None = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return _Response(
            '{"summary": "' + "x" * 60 + '", "responsibilities": ["a","b","c"], '
            '"requirements": ["a","b","c"], "nice_to_haves": []}'
        )


class _FakeOpenAI:
    def __init__(self, **kwargs) -> None:
        self.init_kwargs = kwargs
        self.chat = self
        self.completions = _Completions()


def test_openai_client_requests_json_and_parses(monkeypatch) -> None:
    fake = _FakeOpenAI()
    monkeypatch.setattr("app.services.openai_client.OpenAI", lambda **kwargs: fake)

    client = OpenAIClient(api_key="sk-test", model="gpt-4o-mini")
    parsed = client.complete_json(system="sys", user="usr")

    assert parsed["summary"].startswith("xxx")
    assert fake.completions.kwargs["response_format"] == {"type": "json_object"}
    assert fake.completions.kwargs["model"] == "gpt-4o-mini"


def test_openai_client_rejects_non_json(monkeypatch) -> None:
    fake = _FakeOpenAI()
    fake.completions.create = lambda **kwargs: _Response("not json")
    monkeypatch.setattr("app.services.openai_client.OpenAI", lambda **kwargs: fake)

    with pytest.raises(LLMOutputError):
        OpenAIClient(api_key="sk-test", model="gpt-4o-mini").complete_json(system="s", user="u")


def test_missing_api_key_fails_fast() -> None:
    from app.services.llm import LLMError

    with pytest.raises(LLMError):
        OpenAIClient(api_key="", model="gpt-4o-mini")
