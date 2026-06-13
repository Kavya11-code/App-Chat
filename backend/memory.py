from typing import List

from sqlalchemy.orm import Session

from . import models


def get_universal_memory(db: Session) -> List[models.UniversalMemory]:
    return db.query(models.UniversalMemory).order_by(models.UniversalMemory.timestamp.desc()).all()


def add_memory(db: Session, content: str, source: str = "user") -> models.UniversalMemory:
    entry = models.UniversalMemory(content=content, source=source)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_memory_text(db: Session) -> str:
    memory_items = get_universal_memory(db)
    return "\n".join(f"[{item.source}] {item.content}" for item in reversed(memory_items))


def find_relevant_memory(db: Session, query: str) -> List[models.UniversalMemory]:
    if not query:
        return []
    return (
        db.query(models.UniversalMemory)
        .filter(models.UniversalMemory.content.ilike(f"%{query}%"))
        .order_by(models.UniversalMemory.timestamp.desc())
        .all()
    )
