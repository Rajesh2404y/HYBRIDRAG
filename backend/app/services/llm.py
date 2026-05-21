"""
LLM Service — 3-tier provider chain:
  1. OpenAI (if valid sk- key)
  2. Groq   (if valid gsk_ key) — FREE, llama-3.3-70b
  3. Local  — rule-based knowledge engine for common CS/coding topics
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator

from app.core.config import get_settings
from app.schemas.api import Citation

logger = logging.getLogger("raghybrid.llm")

# ── System prompts ─────────────────────────────────────────────────────────────

_DIRECT_SYSTEM = """You are Aria, a brilliant AI assistant — like ChatGPT but smarter.
Answer clearly, naturally, and helpfully.
- For coding questions: provide working, well-commented code with explanation.
- For conceptual questions: explain with real examples and analogies.
- Use markdown formatting (headers, code blocks, bullet points) for readability.
- Be concise but thorough. Match the depth to the question.
- Never mention documents, PDFs, or retrieval unless explicitly asked.
- Never say "I don't have real-time information" — instead reason from your knowledge and be honest about your cutoff date."""

_RAG_SYSTEM = """You are Aria, an intelligent AI assistant with access to a private knowledge base.
Answer the user's question using the document context provided below.

Rules:
- If context is RELEVANT: use it, cite naturally (e.g. "According to report.pdf, page 3...").
- If context is NOT relevant: ignore it, answer from your own knowledge.
- Never fabricate document content or force irrelevant citations.
- Combine document knowledge with your own reasoning when helpful.
- Be conversational, clear, and genuinely helpful."""


# ── Local knowledge engine ─────────────────────────────────────────────────────

_LOCAL_KNOWLEDGE: dict[str, str] = {
    "linked list": """## Linked List

A **linked list** is a linear data structure where elements (nodes) are connected via pointers.

### Types
- **Singly Linked List** — each node points to the next
- **Doubly Linked List** — each node points to both next and previous
- **Circular Linked List** — last node points back to the first

### Java Implementation
```java
class Node {
    int data;
    Node next;
    Node(int data) { this.data = data; this.next = null; }
}

class LinkedList {
    Node head;

    void insert(int data) {
        Node newNode = new Node(data);
        if (head == null) { head = newNode; return; }
        Node curr = head;
        while (curr.next != null) curr = curr.next;
        curr.next = newNode;
    }

    void print() {
        Node curr = head;
        while (curr != null) { System.out.print(curr.data + " -> "); curr = curr.next; }
        System.out.println("null");
    }
}
```

### Python Implementation
```python
class Node:
    def __init__(self, data):
        self.data = data
        self.next = None

class LinkedList:
    def __init__(self):
        self.head = None

    def insert(self, data):
        new_node = Node(data)
        if not self.head:
            self.head = new_node
            return
        curr = self.head
        while curr.next:
            curr = curr.next
        curr.next = new_node
```

### Complexity
| Operation | Time |
|-----------|------|
| Access    | O(n) |
| Insert (head) | O(1) |
| Insert (tail) | O(n) |
| Delete    | O(n) |

**Advantages:** Dynamic size, efficient insertion/deletion at head
**Disadvantages:** No random access, extra memory for pointers""",

    "binary search": """## Binary Search

**Binary search** finds a target in a **sorted array** by repeatedly halving the search space.

### Algorithm
1. Set `low = 0`, `high = n-1`
2. While `low <= high`: compute `mid = (low + high) / 2`
3. If `arr[mid] == target` → found
4. If `arr[mid] < target` → search right half
5. If `arr[mid] > target` → search left half

### Python
```python
def binary_search(arr, target):
    low, high = 0, len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
```

**Time:** O(log n) | **Space:** O(1)""",

    "bfs": """## Breadth-First Search (BFS)

BFS explores a graph **level by level** using a queue.

### Python
```python
from collections import deque

def bfs(graph, start):
    visited = set([start])
    queue = deque([start])
    result = []
    while queue:
        node = queue.popleft()
        result.append(node)
        for neighbor in graph[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    return result
```

**Time:** O(V + E) | **Space:** O(V)
**Use cases:** Shortest path (unweighted), level-order traversal, connected components""",

    "dfs": """## Depth-First Search (DFS)

DFS explores as far as possible along each branch before backtracking.

### Python (Recursive)
```python
def dfs(graph, node, visited=None):
    if visited is None:
        visited = set()
    visited.add(node)
    print(node)
    for neighbor in graph[node]:
        if neighbor not in visited:
            dfs(graph, neighbor, visited)
    return visited
```

**Time:** O(V + E) | **Space:** O(V)
**Use cases:** Cycle detection, topological sort, maze solving""",

    "stack": """## Stack

A **stack** is a LIFO (Last In, First Out) data structure.

### Python
```python
stack = []
stack.append(1)   # push
stack.append(2)
top = stack.pop() # pop → 2
peek = stack[-1]  # peek → 1
```

**Operations:** push O(1), pop O(1), peek O(1)
**Use cases:** Function call stack, undo/redo, expression evaluation, DFS""",

    "queue": """## Queue

A **queue** is a FIFO (First In, First Out) data structure.

### Python
```python
from collections import deque
q = deque()
q.append(1)      # enqueue
q.append(2)
front = q.popleft()  # dequeue → 1
```

**Operations:** enqueue O(1), dequeue O(1)
**Use cases:** BFS, task scheduling, print spooling""",

    "recursion": """## Recursion

**Recursion** is when a function calls itself to solve a smaller subproblem.

### Key components
1. **Base case** — stops the recursion
2. **Recursive case** — breaks problem into smaller pieces

### Example: Factorial
```python
def factorial(n):
    if n <= 1:      # base case
        return 1
    return n * factorial(n - 1)  # recursive case

# factorial(5) = 5 * 4 * 3 * 2 * 1 = 120
```

### Example: Fibonacci
```python
def fib(n):
    if n <= 1:
        return n
    return fib(n-1) + fib(n-2)
```

**Tip:** Use memoization to avoid redundant calls → O(n) instead of O(2^n)""",

    "sorting": """## Sorting Algorithms

| Algorithm | Best | Average | Worst | Space | Stable |
|-----------|------|---------|-------|-------|--------|
| Bubble Sort | O(n) | O(n²) | O(n²) | O(1) | Yes |
| Selection Sort | O(n²) | O(n²) | O(n²) | O(1) | No |
| Insertion Sort | O(n) | O(n²) | O(n²) | O(1) | Yes |
| Merge Sort | O(n log n) | O(n log n) | O(n log n) | O(n) | Yes |
| Quick Sort | O(n log n) | O(n log n) | O(n²) | O(log n) | No |

### Quick Sort (Python)
```python
def quicksort(arr):
    if len(arr) <= 1:
        return arr
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    mid  = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return quicksort(left) + mid + quicksort(right)
```""",
}


def _local_lookup(question: str) -> str | None:
    """Find a matching local knowledge entry for the question."""
    q = question.lower()
    for key, answer in _LOCAL_KNOWLEDGE.items():
        if key in q:
            return answer
    return None


# ── LLM Service ────────────────────────────────────────────────────────────────

class LLMService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._openai = None
        self._groq = None

        # Always init Groq if available (used as fallback even when OpenAI exists)
        if self.settings.has_groq:
            try:
                from groq import AsyncGroq
                self._groq = AsyncGroq(api_key=self.settings.groq_api_key)
                logger.info("Groq client ready (%s)", self.settings.groq_chat_model)
            except Exception as e:
                logger.warning("Groq init failed: %s", e)

        if self.settings.has_openai:
            try:
                from openai import AsyncOpenAI
                self._openai = AsyncOpenAI(api_key=self.settings.openai_api_key)
                logger.info("LLM provider: OpenAI (%s)", self.settings.openai_chat_model)
            except Exception as e:
                logger.warning("OpenAI init failed: %s", e)

        if self._openai is None and self._groq is not None:
            logger.info("LLM provider: Groq (%s)", self.settings.groq_chat_model)
        elif self._openai is None and self._groq is None:
            logger.info("LLM provider: local knowledge engine")

    def build_context(self, citations: list[Citation]) -> str:
        parts = []
        for idx, c in enumerate(citations, start=1):
            parts.append(f"[{idx}] {c.filename}, page {c.page_number} (score {c.score:.2f})\n{c.evidence}")
        return "\n\n".join(parts)

    async def stream_answer(
        self,
        question: str,
        history: list[dict],
        citations: list[Citation],
        mode: str = "direct",
    ) -> AsyncIterator[str]:
        system = _RAG_SYSTEM if (mode == "retrieval" and citations) else _DIRECT_SYSTEM

        if mode == "retrieval" and citations:
            user_content = f"{question}\n\nKnowledge base context:\n{self.build_context(citations)}"
        else:
            user_content = question

        messages: list[dict] = [{"role": "system", "content": system}]
        if history:
            messages.extend(history[-8:])
        messages.append({"role": "user", "content": user_content})

        async for token in self._stream_with_messages(messages, question=question, citations=citations, mode=mode):
            yield token

    async def _stream_with_messages(
        self,
        messages: list[dict],
        question: str = "",
        citations: list[Citation] | None = None,
        mode: str = "direct",
    ) -> AsyncIterator[str]:
        """Core streaming dispatcher — used by both stream_answer and realtime_agent."""
        # Tier 1: OpenAI
        if self._openai:
            async for token in self._stream_openai(messages):
                yield token
            return

        # Tier 2: Groq (free)
        if self._groq:
            async for token in self._stream_groq(messages):
                yield token
            return

        # Tier 3: Local knowledge engine
        async for token in self._stream_local(question, citations or [], mode):
            yield token

    async def _stream_openai(self, messages: list[dict]) -> AsyncIterator[str]:
        try:
            stream = await self._openai.chat.completions.create(
                model=self.settings.openai_chat_model,
                messages=messages,
                temperature=0.3,
                stream=True,
                max_tokens=2048,
                timeout=60,
            )
            async for event in stream:
                token = event.choices[0].delta.content or ""
                if token:
                    yield token
        except Exception as e:
            err = str(e)
            if "429" in err or "quota" in err.lower() or "insufficient_quota" in err:
                logger.warning("OpenAI quota exceeded — falling back to Groq")
                # Disable OpenAI for this instance so future calls skip it
                self._openai = None
            else:
                logger.warning("OpenAI stream failed: %s", e)
            if self._groq:
                async for token in self._stream_groq(messages):
                    yield token
            else:
                async for token in self._stream_local(messages[-1]["content"], [], "direct"):
                    yield token

    async def _stream_groq(self, messages: list[dict]) -> AsyncIterator[str]:
        try:
            stream = await self._groq.chat.completions.create(
                model=self.settings.groq_chat_model,
                messages=messages,
                temperature=0.3,
                stream=True,
                max_tokens=2048,
            )
            async for event in stream:
                token = event.choices[0].delta.content or ""
                if token:
                    yield token
        except Exception as e:
            logger.warning("Groq stream failed: %s — falling back to local", e)
            async for token in self._stream_local(messages[-1]["content"], [], "direct"):
                yield token

    async def _stream_local(
        self, question: str, citations: list[Citation], mode: str
    ) -> AsyncIterator[str]:
        if mode == "retrieval" and citations:
            lead = citations[0]
            answer = (
                f"Based on **{lead.filename}** (page {lead.page_number}):\n\n"
                f"{lead.evidence[:800]}"
            )
            if len(citations) > 1:
                answer += f"\n\nAdditional source: **{citations[1].filename}**, page {citations[1].page_number}."
        else:
            # Try local knowledge lookup first
            answer = _local_lookup(question)
            if not answer:
                answer = (
                    f"I can help with that! To get full AI-powered answers for **\"{question}\"**, "
                    f"please add a free API key to your `.env` file:\n\n"
                    f"**Option 1 — Groq (Free, fast):**\n"
                    f"1. Go to [console.groq.com](https://console.groq.com/keys)\n"
                    f"2. Create a free account and copy your API key\n"
                    f"3. Add to `backend/.env`: `GROQ_API_KEY=gsk_...`\n"
                    f"4. Restart the backend\n\n"
                    f"**Option 2 — OpenAI:**\n"
                    f"Add to `backend/.env`: `OPENAI_API_KEY=sk-...`\n\n"
                    f"Groq is completely free and provides llama-3.3-70b — excellent for coding and general questions."
                )

        for token in answer.split(" "):
            yield token + " "
            await asyncio.sleep(0.006)
