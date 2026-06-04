"""Tests for configurable lesson LLM factories."""

# ruff: noqa: D103

from typing import Any, cast

import pytest
from _pytest.monkeypatch import MonkeyPatch

from config.settings import LessonWorkflowLLMProvider
from src.lessons.agents import lesson_generator


def test_lesson_generation_llm_factories_use_google_configured_models(monkeypatch: MonkeyPatch) -> None:
    calls = []

    class FakeChatGoogleGenerativeAI:
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)

    monkeypatch.setattr(lesson_generator, "ChatGoogleGenerativeAI", FakeChatGoogleGenerativeAI)
    monkeypatch.setattr(
        lesson_generator.settings,
        "lesson_generation_llm_provider",
        LessonWorkflowLLMProvider.GOOGLE,
    )
    monkeypatch.setattr(lesson_generator.settings, "lesson_generation_strict_model", "gemini-strict-test")
    monkeypatch.setattr(lesson_generator.settings, "lesson_generation_creative_model", "gemini-creative-test")
    monkeypatch.setattr(lesson_generator.settings, "lesson_generation_strict_temperature", 0.1)
    monkeypatch.setattr(lesson_generator.settings, "lesson_generation_creative_temperature", 0.9)
    monkeypatch.setattr(lesson_generator.settings, "gemini_api_key", "gemini-key")

    lesson_generator.get_llm_strict()
    lesson_generator.get_llm()

    assert calls == [
        {
            "model": "gemini-strict-test",
            "temperature": 0.1,
            "api_key": "gemini-key",
            "timeout": 60.0,
            "max_retries": 2,
        },
        {
            "model": "gemini-creative-test",
            "temperature": 0.9,
            "api_key": "gemini-key",
            "timeout": 60.0,
            "max_retries": 2,
        },
    ]


def test_lesson_report_llm_factory_uses_report_config(monkeypatch: MonkeyPatch) -> None:
    calls = []

    class FakeChatGoogleGenerativeAI:
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)

    monkeypatch.setattr(lesson_generator, "ChatGoogleGenerativeAI", FakeChatGoogleGenerativeAI)
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_provider", LessonWorkflowLLMProvider.GOOGLE)
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_model", "gemini-report-test")
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_temperature", 0.2)
    monkeypatch.setattr(lesson_generator.settings, "gemini_api_key", "gemini-key")

    lesson_generator.get_report_llm()

    assert calls == [
        {
            "model": "gemini-report-test",
            "temperature": 0.2,
            "api_key": "gemini-key",
            "timeout": 60.0,
            "max_retries": 2,
        },
    ]


def test_lesson_workflow_llm_factory_supports_openai(monkeypatch: MonkeyPatch) -> None:
    calls = []

    class FakeChatOpenAI:
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)

    monkeypatch.setattr(lesson_generator, "ChatOpenAI", FakeChatOpenAI)
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_provider", LessonWorkflowLLMProvider.OPENAI)
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_model", "gpt-test")
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_temperature", 0.4)
    monkeypatch.setattr(lesson_generator.settings, "openai_api_key", "openai-key")

    lesson_generator.get_report_llm()

    assert calls[0]["model"] == "gpt-test"
    assert calls[0]["temperature"] == 0.4
    assert calls[0]["api_key"].get_secret_value() == "openai-key"
    assert calls[0]["timeout"] == 60.0
    assert calls[0]["max_retries"] == 2


def test_lesson_workflow_llm_factory_supports_anthropic(monkeypatch: MonkeyPatch) -> None:
    calls = []

    class FakeChatAnthropic:
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)

    monkeypatch.setattr(lesson_generator, "ChatAnthropic", FakeChatAnthropic)
    monkeypatch.setattr(
        lesson_generator.settings,
        "lesson_generation_llm_provider",
        LessonWorkflowLLMProvider.ANTHROPIC,
    )
    monkeypatch.setattr(lesson_generator.settings, "lesson_generation_creative_model", "claude-test")
    monkeypatch.setattr(lesson_generator.settings, "lesson_generation_creative_temperature", 0.4)
    monkeypatch.setattr(lesson_generator.settings, "anthropic_api_key", "anthropic-key")

    lesson_generator.get_llm()

    assert calls[0]["model_name"] == "claude-test"
    assert calls[0]["temperature"] == 0.4
    assert calls[0]["timeout"] == 60.0
    assert calls[0]["max_retries"] == 2
    assert calls[0]["stop"] is None
    assert calls[0]["api_key"].get_secret_value() == "anthropic-key"


def test_lesson_workflow_llm_factory_wraps_optional_same_provider_fallback(monkeypatch: MonkeyPatch) -> None:
    calls = []

    class FakeChatOpenAI:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs
            calls.append(kwargs)

        def with_fallbacks(self, fallbacks: list[object]) -> tuple["FakeChatOpenAI", list[object]]:
            return (self, fallbacks)

    monkeypatch.setattr(lesson_generator, "ChatOpenAI", FakeChatOpenAI)
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_provider", LessonWorkflowLLMProvider.OPENAI)
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_model", "gpt-5.5")
    monkeypatch.setattr(
        lesson_generator.settings,
        "lesson_report_fallback_llm_provider",
        LessonWorkflowLLMProvider.OPENAI,
    )
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_fallback_llm_model", "gpt-4o")
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_temperature", 0.4)
    monkeypatch.setattr(lesson_generator.settings, "openai_api_key", "openai-key")

    primary, fallbacks = cast(Any, lesson_generator.get_report_llm())

    assert primary.kwargs["model"] == "gpt-5.5"
    assert fallbacks[0].kwargs["model"] == "gpt-4o"
    assert calls[0]["temperature"] == calls[1]["temperature"] == 0.4


def test_lesson_workflow_llm_factory_requires_complete_fallback_config(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_provider", LessonWorkflowLLMProvider.GOOGLE)
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_llm_model", "gemini-report")
    monkeypatch.setattr(
        lesson_generator.settings,
        "lesson_report_fallback_llm_provider",
        LessonWorkflowLLMProvider.OPENAI,
    )
    monkeypatch.setattr(lesson_generator.settings, "lesson_report_fallback_llm_model", None)

    with pytest.raises(ValueError, match="fallback provider and fallback model"):
        lesson_generator.get_report_llm()
