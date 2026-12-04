"""LLM factory with Gemini primary, Groq fallback, and retry-with-backoff."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, TypeVar

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from pydantic import BaseModel

from app.config import get_settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


def get_primary_llm(
    *,
    gemini_api_key: str | None = None,
    temperature: float = 0.2,
) -> BaseChatModel | None:
    """Return configured Gemini chat model if an API key is available."""
    settings = get_settings()
    key = gemini_api_key or settings.gemini_api_key
    if not key:
        return None
    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=key,
        temperature=temperature,
    )


def get_fallback_llm(
    *,
    groq_api_key: str | None = None,
    temperature: float = 0.2,
) -> BaseChatModel | None:
    """Return configured Groq chat model if an API key is available."""
    settings = get_settings()
    key = groq_api_key or settings.groq_api_key
    if not key:
        return None
    return ChatGroq(
        model=settings.groq_model,
        api_key=key,
        temperature=temperature,
    )


async def invoke_structured_with_fallback(
    schema: type[T],
    messages: list[Any],
    *,
    gemini_api_key: str | None = None,
    groq_api_key: str | None = None,
    max_retries: int = 2,
) -> T:
    """Invoke structured LLM output with exponential backoff and Groq fallback."""
    providers: list[tuple[str, BaseChatModel]] = []
    primary = get_primary_llm(gemini_api_key=gemini_api_key)
    fallback = get_fallback_llm(groq_api_key=groq_api_key)
    if primary is not None:
        providers.append(("gemini", primary))
    if fallback is not None:
        providers.append(("groq", fallback))

    if not providers:
        raise RuntimeError(
            "No LLM API key configured. Set GEMINI_API_KEY or GROQ_API_KEY, or pass X-Gemini-Key."
        )

    last_exc: Exception | None = None
    for name, model in providers:
        structured = model.with_structured_output(schema)
        for attempt in range(max_retries + 1):
            try:
                result = await structured.ainvoke(messages)
                return result  # type: ignore[return-value]
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "LLM %s attempt %d/%d failed: %s",
                    name,
                    attempt + 1,
                    max_retries + 1,
                    exc,
                )
                if attempt < max_retries:
                    await asyncio.sleep(1.5 * (2**attempt))

    raise RuntimeError(f"All LLM providers failed: {last_exc}") from last_exc
