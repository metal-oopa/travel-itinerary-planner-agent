"""Web search tool: Tavily primary, DuckDuckGo (ddgs) fallback, Jina Reader extraction."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


async def web_search(
    query: str,
    *,
    max_results: int = 5,
    tavily_api_key: str | None = None,
) -> list[dict[str, Any]]:
    """Search the web using Tavily if configured, falling back to DuckDuckGo."""
    settings = get_settings()
    key = tavily_api_key or settings.tavily_api_key

    if key:
        try:
            from tavily import AsyncTavilyClient

            client = AsyncTavilyClient(api_key=key)
            resp = await client.search(query=query, max_results=max_results)
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                    "source": "tavily",
                }
                for r in resp.get("results", [])
            ]
        except Exception as exc:
            logger.warning("Tavily search failed, falling back to DuckDuckGo: %s", exc)

    try:
        from ddgs import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        return [
            {
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "content": r.get("body", ""),
                "source": "ddgs",
            }
            for r in results
        ]
    except Exception as exc:
        logger.warning("DuckDuckGo search failed: %s", exc)
        return []


async def fetch_jina_markdown(url: str, *, timeout: float = 8.0) -> str:
    """Fetch clean markdown content from a URL using Jina Reader."""
    target = f"https://r.jina.ai/{url}"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(target)
            resp.raise_for_status()
            return resp.text[:12000]
    except Exception as exc:
        logger.warning("Jina Reader failed for %s: %s", url, exc)
        return ""
