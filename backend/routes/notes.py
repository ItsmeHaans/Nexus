# backend/routes/notes.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from backend.database import get_db
from backend.models.note import Note
from backend.schemas.note import NoteCreate, NoteUpdate, NoteOut

router = APIRouter(prefix="/api/notes", tags=["notes"])

@router.get("/", response_model=List[NoteOut])
def get_notes(search: Optional[str] = Query(None), db: Session = Depends(get_db)):
    q = db.query(Note)
    if search:
        q = q.filter(Note.content.ilike(f"%{search}%") | Note.title.ilike(f"%{search}%"))
    return q.order_by(Note.updated_at.desc()).all()

@router.post("/", response_model=NoteOut, status_code=201)
def create_note(data: NoteCreate, db: Session = Depends(get_db)):
    n = Note(**data.model_dump())
    db.add(n); db.commit(); db.refresh(n)
    return n

@router.patch("/{note_id}", response_model=NoteOut)
def update_note(note_id: int, data: NoteUpdate, db: Session = Depends(get_db)):
    n = db.query(Note).filter(Note.id == note_id).first()
    if not n: raise HTTPException(404, "Note tidak ditemukan")
    for f, v in data.model_dump(exclude_unset=True).items():
        setattr(n, f, v)
    db.commit(); db.refresh(n)
    return n

@router.delete("/{note_id}", status_code=204)
def delete_note(note_id: int, db: Session = Depends(get_db)):
    n = db.query(Note).filter(Note.id == note_id).first()
    if not n: raise HTTPException(404, "Note tidak ditemukan")
    db.delete(n); db.commit()