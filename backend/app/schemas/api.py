from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = ""


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str

    class Config:
        from_attributes = True


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    description: str = ""
    color: str = "#36c2ff"


class CollectionOut(BaseModel):
    id: str
    name: str
    description: str
    color: str
    created_at: datetime
    updated_at: datetime
    document_count: int = 0


class DocumentOut(BaseModel):
    id: str
    collection_id: str
    filename: str
    size_bytes: int
    page_count: int
    status: str
    error: str = ""
    created_at: datetime

    class Config:
        from_attributes = True


class Citation(BaseModel):
    document_id: str
    filename: str
    page_number: int
    chunk_id: str
    evidence: str
    score: float


class WebSource(BaseModel):
    title: str
    url: str
    snippet: str
    published_date: str = ""


class SearchRequest(BaseModel):
    query: str
    collection_id: str | None = None
    top_k: int = 8


class SearchResult(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    content: str
    score: float
    confidence: Literal["high", "medium", "low"]
    highlights: list[str]


class ChatCreate(BaseModel):
    collection_id: str | None = None
    title: str = "New chat"


class ChatOut(BaseModel):
    id: str
    collection_id: str | None
    title: str
    summary: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: list[Citation] = []
    retrieval_trace: dict[str, Any] = {}
    created_at: datetime

    class Config:
        from_attributes = True


class ChatMessageRequest(BaseModel):
    chat_id: str | None = None
    collection_id: str | None = None
    message: str

