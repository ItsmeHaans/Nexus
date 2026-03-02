"""
backend/routes/academic.py
Academic tasks: Quiz/Exam | AOL/Task | Mentor/FP
Endpoints: GET, POST, PUT, DELETE
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import date
from pydantic import BaseModel

from backend.database import get_db
from backend.models.academic import AcademicTask

router = APIRouter(prefix="/api/academic", tags=["academic"])

class TaskCreate(BaseModel):
    title:    str
    due_date: date
    link:     Optional[str] = None
    type:     str
    column:   str

class TaskOut(BaseModel):
    id:       int
    title:    str
    due_date: str
    link:     Optional[str]
    type:     str
    column:   str
    class Config:
        from_attributes = True

class TasksGrouped(BaseModel):
    quiz:   List[TaskOut]
    aol:    List[TaskOut]
    mentor: List[TaskOut]

VALID_COLUMNS = {"quiz", "aol", "mentor"}

def serialize(task):
    return TaskOut(id=task.id, title=task.title,
        due_date=task.due_date.isoformat() if task.due_date else "",
        link=task.link, type=task.type, column=task.column)

@router.get("/tasks", response_model=TasksGrouped)
def get_tasks(db: Session = Depends(get_db)):
    all_tasks = db.query(AcademicTask).order_by(AcademicTask.due_date).all()
    return TasksGrouped(
        quiz=[serialize(t) for t in all_tasks if t.column == "quiz"],
        aol=[serialize(t) for t in all_tasks if t.column == "aol"],
        mentor=[serialize(t) for t in all_tasks if t.column == "mentor"])

@router.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    if payload.column not in VALID_COLUMNS:
        raise HTTPException(400, f"Invalid column '{payload.column}'")
    task = AcademicTask(title=payload.title, due_date=payload.due_date,
        link=payload.link, type=payload.type, column=payload.column)
    db.add(task); db.commit(); db.refresh(task)
    return serialize(task)

@router.put("/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: int, payload: TaskCreate, db: Session = Depends(get_db)):
    task = db.query(AcademicTask).filter(AcademicTask.id == task_id).first()
    if not task: raise HTTPException(404, "Task not found")
    if payload.column not in VALID_COLUMNS:
        raise HTTPException(400, f"Invalid column '{payload.column}'")
    task.title=payload.title; task.due_date=payload.due_date
    task.link=payload.link; task.type=payload.type; task.column=payload.column
    db.commit(); db.refresh(task)
    return serialize(task)

@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(AcademicTask).filter(AcademicTask.id == task_id).first()
    if not task: raise HTTPException(404, "Task not found")
    db.delete(task); db.commit()