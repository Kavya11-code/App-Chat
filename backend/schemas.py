from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ThreadCreate(BaseModel):
    title: str


class ThreadResponse(BaseModel):
    id: int
    title: str
    created_at: datetime

    class Config:
        orm_mode = True


class MessageCreate(BaseModel):
    thread_id: int
    role: str
    content: str


class MessageResponse(BaseModel):
    id: int
    thread_id: int
    role: str
    content: str
    timestamp: datetime

    class Config:
        orm_mode = True


class ChatRequest(BaseModel):
    thread_id: int
    message: str


class ChatResponse(BaseModel):
    response: str


class MemoryItem(BaseModel):
    id: int
    content: str
    source: str
    timestamp: datetime

    class Config:
        orm_mode = True


class SearchResult(BaseModel):
    thread_id: int
    message_id: int
    role: str
    content: str
    timestamp: datetime
    thread_title: Optional[str]


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
