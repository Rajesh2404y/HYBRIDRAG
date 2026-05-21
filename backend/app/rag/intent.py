"""
Intent classifier — decides whether a query needs document retrieval
or can be answered directly from LLM knowledge.

Uses a scoring approach: accumulate evidence for DIRECT vs RETRIEVAL,
pick the winner. This is far more robust than pure regex matching.
"""
from __future__ import annotations
import re


# ── Signal sets ────────────────────────────────────────────────────────────────

# Strong doc-reference signals → push toward RETRIEVAL
_DOC_PATTERNS: list[tuple[re.Pattern, int]] = [
    (re.compile(r"\b(my|the|this|our)\s+(document|pdf|file|upload|resume|report|paper|notes?|dataset|spreadsheet)\b", re.I), 10),
    (re.compile(r"\buploaded\b", re.I), 10),
    (re.compile(r"\bpage\s+\d+\b", re.I), 10),
    (re.compile(r"\bchapter\s+\d+\b", re.I), 8),
    (re.compile(r"\b(summarize|summarise)\s+(the|my|this|our)\b", re.I), 10),
    (re.compile(r"\baccording to (the|my|this)\b", re.I), 8),
    (re.compile(r"\bwhat does (the|my|this).{0,40}say\b", re.I), 10),
    (re.compile(r"\b(find|search|look)\s+(in|through|across|my|the|our)\b", re.I), 9),
    (re.compile(r"\bfrom (the|my|our) (document|pdf|file|report|upload|knowledge base)\b", re.I), 9),
    (re.compile(r"\bin (the|my|our) (document|pdf|file|report|upload)\b", re.I), 8),
    (re.compile(r"\b(compare|contrast) (the|my|our) (document|pdf|file|resume|report)\b", re.I), 9),
    (re.compile(r"\b(knowledge base|my knowledge|my workspace|my collection|my sources)\b", re.I), 9),
    (re.compile(r"\battachment\b", re.I), 8),
    (re.compile(r"\.pdf\b", re.I), 10),
]

# Strong general/coding/AI signals → push toward DIRECT
_DIRECT_PATTERNS: list[tuple[re.Pattern, int]] = [
    # Explicit coding topics
    (re.compile(r"\b(linked list|binary tree|binary search|hash ?map|hash ?table|stack|queue|heap|trie|graph|bfs|dfs|dijkstra|dynamic programming|memoization|recursion|sorting|quicksort|mergesort|bubble sort|insertion sort)\b", re.I), 12),
    (re.compile(r"\b(array|string|integer|float|boolean|pointer|reference|null|nil|void)\b", re.I), 6),
    (re.compile(r"\b(function|method|class|object|interface|abstract|inheritance|polymorphism|encapsulation|overload|override)\b", re.I), 7),
    (re.compile(r"\b(algorithm|complexity|big.?o|time complexity|space complexity)\b", re.I), 10),
    # Programming languages
    (re.compile(r"\b(python|java|javascript|typescript|c\+\+|c#|golang|go|rust|kotlin|swift|ruby|php|scala|r\b|matlab|bash|shell|powershell)\b", re.I), 8),
    # Frameworks / tools
    (re.compile(r"\b(react|vue|angular|next\.?js|node\.?js|express|django|flask|fastapi|spring|laravel|rails|tensorflow|pytorch|pandas|numpy|sklearn)\b", re.I), 8),
    # Web / DB
    (re.compile(r"\b(html|css|sql|nosql|mongodb|postgres|mysql|redis|graphql|rest|api|json|xml|http|https|websocket)\b", re.I), 7),
    # AI / ML concepts
    (re.compile(r"\b(machine learning|deep learning|neural network|transformer|llm|gpt|bert|embedding|vector|attention|fine.?tun|rag|retrieval augmented)\b", re.I), 8),
    # General knowledge question starters
    (re.compile(r"^(what is|what are|explain|how (does|do|to|can)|why (does|do|is|are)|define|tell me about|describe|difference between|compare)\b", re.I), 8),
    # Imperative coding requests
    (re.compile(r"^(write|create|build|implement|generate|show|give|make|code|program|design)\b", re.I), 9),
    (re.compile(r"\b(example|examples|sample|demo|tutorial|snippet|template)\b", re.I), 5),
    (re.compile(r"\b(pros and cons|advantages|disadvantages|benefits|drawbacks|use case)\b", re.I), 5),
    # Conversational
    (re.compile(r"^(hi|hello|hey|thanks|thank you|ok|okay|sure|yes|no|great|awesome)\b", re.I), 15),
    (re.compile(r"\b(help me|can you|could you|please|i want to|i need to|i am trying)\b", re.I), 4),
]


def _score(query: str) -> tuple[int, int]:
    """Return (direct_score, retrieval_score)."""
    direct = 0
    retrieval = 0
    for pattern, weight in _DIRECT_PATTERNS:
        if pattern.search(query):
            direct += weight
    for pattern, weight in _DOC_PATTERNS:
        if pattern.search(query):
            retrieval += weight
    return direct, retrieval


def classify_intent(query: str, has_documents: bool = False) -> str:
    """
    Returns:
        "direct"    — answer from LLM knowledge, skip retrieval
        "retrieval" — use hybrid RAG pipeline
    """
    q = query.strip()
    if not q:
        return "direct"

    direct_score, retrieval_score = _score(q)

    # Doc signals always win if they score higher
    if retrieval_score > direct_score:
        return "retrieval"

    # Strong direct signal wins regardless of whether docs exist
    if direct_score > 0 and direct_score >= retrieval_score:
        return "direct"

    # No signals at all — use document presence as tiebreaker
    # but only for longer queries that might be about the docs
    if has_documents and len(q.split()) >= 6:
        return "retrieval"

    return "direct"
