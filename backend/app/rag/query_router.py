"""
Query Router — 3-way intent classifier:
  "direct"     → LLM knowledge (coding, concepts, general AI)
  "retrieval"  → Hybrid RAG (user's uploaded documents)
  "web_search" → Real-time web search (current events, live data)
"""
from __future__ import annotations
import re

# ── Real-time / current-event signals ─────────────────────────────────────────
_WEB_PATTERNS: list[tuple[re.Pattern, int]] = [
    # Temporal anchors
    (re.compile(r"\b(today|tonight|right now|at the moment|as of (today|now|2024|2025|2026|2027))\b", re.I), 12),
    (re.compile(r"\b(current(ly)?|latest|recent(ly)?|live|real.?time|up.?to.?date|breaking)\b", re.I), 10),
    (re.compile(r"\b(this (week|month|year|season)|last (week|month|year|night))\b", re.I), 9),
    (re.compile(r"\b(in (january|february|march|april|may|june|july|august|september|october|november|december)\s+20\d\d)\b", re.I), 10),
    (re.compile(r"\b20(2[4-9]|3\d)\b", re.I), 6),  # years 2024-2039
    # News / events
    (re.compile(r"\b(news|headline|update|announcement|launch|release|event|incident|accident|disaster|crisis)\b", re.I), 8),
    (re.compile(r"\b(election|vote|voted|won|winner|result|score|match|game|tournament|championship|final)\b", re.I), 9),
    (re.compile(r"\b(ipl|world cup|olympics|super bowl|premier league|champions league|nba|nfl|fifa)\b", re.I), 10),
    # People / politics
    (re.compile(r"\b(prime minister|president|cm|chief minister|governor|ceo|chairman|minister|secretary)\b", re.I), 8),
    (re.compile(r"\b(who (is|was|are|were) (the )?(current|new|latest|now))\b", re.I), 11),
    (re.compile(r"\b(who (won|leads?|heads?|runs?|became|appointed|elected|sworn))\b", re.I), 10),
    # Finance / markets
    (re.compile(r"\b(price|cost|rate|stock|share|market|crypto|bitcoin|ethereum|dollar|rupee|euro|forex)\b", re.I), 8),
    (re.compile(r"\b(sensex|nifty|nasdaq|dow jones|s&p|bse|nse)\b", re.I), 10),
    # Weather / live data
    (re.compile(r"\b(weather|temperature|forecast|rain|humidity|wind speed)\b", re.I), 10),
    # Explicit web intent
    (re.compile(r"\b(search (the )?(web|internet|online)|look (it )?up online|find (the )?latest)\b", re.I), 12),
    (re.compile(r"\b(what('s| is) happening|what happened (to|in|with)|tell me about (the )?latest)\b", re.I), 9),
]

# ── Document signals ───────────────────────────────────────────────────────────
_DOC_PATTERNS: list[tuple[re.Pattern, int]] = [
    (re.compile(r"\b(my|the|this|our)\s+(document|pdf|file|upload|resume|report|paper|notes?|dataset)\b", re.I), 10),
    (re.compile(r"\b(uploaded|attachment|\.pdf)\b", re.I), 10),
    (re.compile(r"\b(page\s+\d+|chapter\s+\d+)\b", re.I), 9),
    (re.compile(r"\b(summarize|summarise)\s+(the|my|this|our)\b", re.I), 10),
    (re.compile(r"\b(according to|what does).{0,40}(say|mention|state)\b", re.I), 9),
    (re.compile(r"\b(find|search|look)\s+(in|through|across|my|the|our)\b", re.I), 9),
    (re.compile(r"\b(knowledge base|my knowledge|my workspace|my collection|my sources)\b", re.I), 9),
]

# ── Direct / LLM signals ───────────────────────────────────────────────────────
_DIRECT_PATTERNS: list[tuple[re.Pattern, int]] = [
    (re.compile(r"\b(linked list|binary tree|binary search|hash ?map|stack|queue|heap|trie|graph|bfs|dfs|dynamic programming|recursion|sorting|quicksort)\b", re.I), 12),
    (re.compile(r"\b(algorithm|complexity|big.?o|time complexity|space complexity)\b", re.I), 10),
    (re.compile(r"\b(python|java|javascript|typescript|c\+\+|c#|golang|rust|kotlin|swift|ruby|php|scala|bash)\b", re.I), 8),
    (re.compile(r"\b(react|vue|angular|next\.?js|node\.?js|django|flask|fastapi|spring|tensorflow|pytorch|pandas|numpy)\b", re.I), 8),
    (re.compile(r"\b(html|css|sql|nosql|mongodb|postgres|mysql|redis|graphql|rest|api|json|http|websocket)\b", re.I), 7),
    (re.compile(r"\b(machine learning|deep learning|neural network|transformer|llm|gpt|bert|embedding|vector|attention|fine.?tun|rag)\b", re.I), 8),
    (re.compile(r"^(what is|what are|explain|how (does|do|to|can)|why (does|do|is|are)|define|describe|difference between)\b", re.I), 7),
    (re.compile(r"^(write|create|build|implement|generate|show|give|make|code|program|design)\b", re.I), 9),
    (re.compile(r"^(hi|hello|hey|thanks|thank you|ok|okay|sure|yes|no|great|awesome)\b", re.I), 15),
]


def _score(query: str) -> tuple[int, int, int]:
    """Return (direct_score, retrieval_score, web_score)."""
    direct = sum(w for p, w in _DIRECT_PATTERNS if p.search(query))
    retrieval = sum(w for p, w in _DOC_PATTERNS if p.search(query))
    web = sum(w for p, w in _WEB_PATTERNS if p.search(query))
    return direct, retrieval, web


def classify_query(query: str, has_documents: bool = False) -> str:
    """
    Returns:
        "direct"     — answer from LLM knowledge
        "retrieval"  — use hybrid RAG pipeline
        "web_search" — fetch real-time web data
    """
    q = query.strip()
    if not q:
        return "direct"

    direct, retrieval, web = _score(q)

    # Web search wins if it scores highest and has meaningful signal
    if web > 0 and web >= direct and web >= retrieval:
        return "web_search"

    # Doc signals win over direct
    if retrieval > direct:
        return "retrieval"

    # Strong direct signal
    if direct > 0:
        return "direct"

    # No signals — use doc presence as tiebreaker for longer queries
    if has_documents and len(q.split()) >= 6:
        return "retrieval"

    return "direct"
