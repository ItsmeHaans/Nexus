# backend/routes/routines.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.database import get_db
from backend.models.routine import Routine
from backend.schemas.routine import RoutineCreate, RoutineUpdate, RoutineOut

router = APIRouter(prefix="/api/routines", tags=["routines"])

@router.get("/", response_model=List[RoutineOut])
def get_routines(db: Session = Depends(get_db)):
    return db.query(Routine).order_by(Routine.time_of_day).all()

@router.post("/", response_model=RoutineOut, status_code=201)
def create_routine(data: RoutineCreate, db: Session = Depends(get_db)):
    r = Routine(**data.model_dump())
    db.add(r); db.commit(); db.refresh(r)
    return r

@router.patch("/{routine_id}", response_model=RoutineOut)
def update_routine(routine_id: int, data: RoutineUpdate, db: Session = Depends(get_db)):
    r = db.query(Routine).filter(Routine.id == routine_id).first()
    if not r: raise HTTPException(404, "Routine tidak ditemukan")
    for f, v in data.model_dump(exclude_unset=True).items():
        setattr(r, f, v)
    db.commit(); db.refresh(r)
    return r

@router.delete("/{routine_id}", status_code=204)
def delete_routine(routine_id: int, db: Session = Depends(get_db)):
    r = db.query(Routine).filter(Routine.id == routine_id).first()
    if not r: raise HTTPException(404, "Routine tidak ditemukan")
    db.delete(r); db.commit()