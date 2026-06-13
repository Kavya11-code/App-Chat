from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from . import llm, memory, models, schemas
from .database import SessionLocal

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/threads", response_model=schemas.ThreadResponse)
def create_thread(thread_create: schemas.ThreadCreate, db: Session = Depends(get_db)):
    if not thread_create.title.strip():
        raise HTTPException(status_code=400, detail="Thread title must not be empty.")
    thread = models.Thread(title=thread_create.title.strip())
    db.add(thread)
    db.commit()
    db.refresh(thread)
    return thread


@router.get("/threads", response_model=List[schemas.ThreadResponse])
def list_threads(db: Session = Depends(get_db)):
    return db.query(models.Thread).order_by(models.Thread.created_at.desc()).all()


@router.get("/threads/{thread_id}/messages", response_model=List[schemas.MessageResponse])
def get_thread_messages(thread_id: int, db: Session = Depends(get_db)):
    thread = db.query(models.Thread).filter(models.Thread.id == thread_id).first()
    if thread is None:
        raise HTTPException(status_code=404, detail="Thread not found.")
    return db.query(models.Message).filter(models.Message.thread_id == thread_id).order_by(models.Message.timestamp.asc()).all()


@router.get("/memory", response_model=List[schemas.MemoryItem])
def get_memory(db: Session = Depends(get_db)):
    return memory.get_universal_memory(db)


@router.get("/search", response_model=schemas.SearchResponse)
def search(query: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    messages = (
        db.query(models.Message, models.Thread)
        .join(models.Thread, models.Message.thread_id == models.Thread.id)
        .filter(models.Message.content.ilike(f"%{query}%"))
        .order_by(models.Message.timestamp.desc())
        .all()
    )

    results = [
        schemas.SearchResult(
            thread_id=message.thread_id,
            message_id=message.id,
            role=message.role,
            content=message.content,
            timestamp=message.timestamp,
            thread_title=thread.title,
        )
        for message, thread in messages
    ]
    return schemas.SearchResponse(query=query, results=results)


@router.post("/chat", response_model=schemas.ChatResponse)
def chat(request: schemas.ChatRequest, db: Session = Depends(get_db)):
    thread = db.query(models.Thread).filter(models.Thread.id == request.thread_id).first()
    if thread is None:
        raise HTTPException(status_code=404, detail="Thread not found.")

    user_message = models.Message(
        thread_id=request.thread_id,
        role="user",
        content=request.message.strip(),
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    thread_messages = db.query(models.Message).filter(models.Message.thread_id == request.thread_id).order_by(models.Message.timestamp.asc()).all()
    thread_history = "\n".join(f"{msg.role}: {msg.content}" for msg in thread_messages)
    memory_text = memory.get_memory_text(db)

    cross_thread_messages = (
        db.query(models.Message)
        .filter(models.Message.thread_id != request.thread_id)
        .order_by(models.Message.timestamp.desc())
        .limit(20)
        .all()
    )
    cross_thread_text = "\n".join(f"{msg.role}: {msg.content}" for msg in reversed(cross_thread_messages))

    relevant_memory_items = memory.find_relevant_memory(db, request.message)
    if relevant_memory_items:
        extra_memory = "\n".join(f"{item.source}: {item.content}" for item in relevant_memory_items)
        if extra_memory:
            memory_text += "\n" + extra_memory

    try:
        response_text = llm.call_gemini(request.message, thread_history, memory_text, cross_thread_text)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    assistant_message = models.Message(
        thread_id=request.thread_id,
        role="assistant",
        content=response_text,
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    memory.add_memory(db, request.message.strip(), source="user")
    memory.add_memory(db, response_text.strip(), source="assistant")

    return schemas.ChatResponse(response=response_text)
