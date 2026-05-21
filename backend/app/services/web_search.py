"""
Web Search Service — real-time information retrieval.

Provider chain:
  1. Tavily API  (best quality, structured results)
  2. DuckDuckGo  (free, no API key needed — fallback)
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx

from app.core.config import get_settings

logger = logging.getLogger("raghybrid.websearch")

_TIMEOUT = 10.0
_MAX_RESULTS = 5


@dataclass
class WebResult:
    title: str
    url: str
    snippet: str
    published_date: str = ""

    def to_context(self, idx: int) -> str:
        date_str = f" ({self.published_date})" if self.published_date else ""
        return f"[{idx}] {self.title}{date_str}\nSource: {self.url}\n{self.snippet}"


async def search_web(query: str) -> list[WebResult]:
    """Search the web and return structured results. Tries Tavily first, then DuckDuckGo."""
    settings = get_settings()

    if settings.tavily_api_key:
        try:
            results = await _tavily_search(query, settings.tavily_api_key)
            if results:
                logger.info("Tavily returned %d results for: %s", len(results), query[:60])
                return results
        except Exception as e:
            logger.warning("Tavily search failed: %s — falling back to DuckDuckGo", e)

    try:
        results = await _ddg_search(query)
        logger.info("DuckDuckGo returned %d results for: %s", len(results), query[:60])
        return results
    except Exception as e:
        logger.warning("DuckDuckGo search failed: %s", e)
        return []


async def _tavily_search(query: str, api_key: str) -> list[WebResult]:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        resp = await client.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "search_depth": "basic",
                "max_results": _MAX_RESULTS,
                "include_answer": False,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return [
            WebResult(
                title=r.get("title", ""),
                url=r.get("url", ""),
                snippet=r.get("content", "")[:600],
                published_date=r.get("published_date", ""),
            )
            for r in data.get("results", [])
        ]


async def _ddg_search(query: str) -> list[WebResult]:
    """DuckDuckGo Instant Answer API — free, no key required."""
    async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
        resp = await client.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"},
            headers={"User-Agent": "Mozilla/5.0 (compatible; HybridRAG/1.0)"},
        )
        resp.raise_for_status()
        data = resp.json()

    results: list[WebResult] = []

    # Abstract (main answer)
    if data.get("AbstractText") and data.get("AbstractURL"):
        results.append(WebResult(
            title=data.get("Heading", query),
            url=data["AbstractURL"],
            snippet=data["AbstractText"][:600],
        ))

    # Related topics
    for topic in data.get("RelatedTopics", [])[:_MAX_RESULTS - len(results)]:
        if isinstance(topic, dict) and topic.get("Text") and topic.get("FirstURL"):
            results.append(WebResult(
                title=topic.get("Text", "")[:80],
                url=topic["FirstURL"],
                snippet=topic["Text"][:400],
            ))

    # If DDG instant answer is empty, try a lightweight HTML scrape via DDG HTML
    if not results:
        results = await _ddg_html_search(query, client if False else None)

    return results[:_MAX_RESULTS]


async def _ddg_html_search(query: str, _client=None) -> list[WebResult]:
    """Fallback: scrape DuckDuckGo HTML results."""
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
            resp = await client.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            )
            resp.raise_for_status()
            text = resp.text

        import re
        results: list[WebResult] = []
        # Extract result snippets from DDG HTML
        snippets = re.findall(
            r'class="result__snippet"[^>]*>(.*?)</a>',
            text, re.DOTALL
        )
        titles = re.findall(r'class="result__a"[^>]*>(.*?)</a>', text, re.DOTALL)
        urls = re.findall(r'class="result__url"[^>]*>(.*?)</span>', text, re.DOTALL)

        import html as html_lib
        for i in range(min(len(snippets), _MAX_RESULTS)):
            title = html_lib.unescape(re.sub(r"<[^>]+>", "", titles[i] if i < len(titles) else "")).strip()
            url = html_lib.unescape((urls[i] if i < len(urls) else "").strip())
            snippet = html_lib.unescape(re.sub(r"<[^>]+>", "", snippets[i])).strip()
            if snippet:
                results.append(WebResult(title=title or query, url=url or "https://duckduckgo.com", snippet=snippet[:400]))
        return results
    except Exception as e:
        logger.warning("DDG HTML scrape failed: %s", e)
        return []
