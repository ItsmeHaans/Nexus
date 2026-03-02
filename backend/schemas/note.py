from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class NoteBase(BaseModel):
    title:   Optional[str] = None
    content: str
    tags:    Optional[str] = None

class NoteCreate(NoteBase):
    pass

class NoteUpdate(BaseModel):
    title:   Optional[str] = None
    content: Optional[str] = None
    tags:    Optional[str] = None

class NoteOut(NoteBase):
    id:         int
    created_at: datetime
    updated_at: Optional[datetime] = None
    model_config = {"from_attributes": True}
