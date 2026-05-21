"""
Real-Time Agent — orchestrates web search → LLM synthesis pipeline.
Produces streaming tokens with grounded, cited answers.
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timezone

from app.services.web_search import WebResult, search_web


_WEB_SYSTEM = """You are Aria, a real-time AI assistant like Perplexity AI.
You have access to fresh web search results fetched right now.

Rules:
- Answer using the web results provided. Be direct and factual.
- Cite sources naturally: "According to [Source Title]..." or "As of [date], [fact] (Source: URL)".
- If results are conflicting, mention the most recent/authoritative one.
- If results don't fully answer the question, say what you found and note the limitation.
- Be conversational, concise, and confident. No robotic disclaimers.
- Never say "I don't have real-time information" — you DO have it right now."""


def _build_web_context(results: list[WebResult]) -> str:
    if not results:
        return "No web results found."
    now = datetime.now(timezone.utc).strftime("%B %d, %Y %H:%M UTC")
    header = f"[Web search results — fetched {now}]\n\n"
    return header + "\n\n".join(r.to_context(i + 1) for i, r in enumerate(results))


async def stream_web_answer(
    question: str,
    history: list[dict],
    llm_service,  # LLMService instance — avoids circular import
) -> AsyncIterator[tuple[str, list[WebResult]]]:
    """
    Yields (token, web_results) tuples.
    web_results is populated only on the first yield (empty string token).
    """
    results = await search_web(question)

    # Yield results metadata first (empty token signals metadata)
    yield ("", results)

    context = _build_web_context(results)

    if results:
        user_content = f"{question}\n\nWeb search results:\n{context}"
    else:
        # Graceful fallback: answer from LLM knowledge with honest framing
        user_content = (
            f"{question}\n\n"
            "[Note: Web search returned no results. Answer from your knowledge "
            "and clearly state the knowledge cutoff if relevant.]"
        )

    messages: list[dict] = [{"role": "system", "content": _WEB_SYSTEM}]
    if history:
        messages.extend(history[-6:])
    messages.append({"role": "user", "content": user_content})

    async for token in llm_service._stream_with_messages(messages):
        yield (token, [])
