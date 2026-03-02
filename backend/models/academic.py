"""
backend/models/academic.py
SQLAlchemy model for academic tasks
"""
from sqlalchemy import Column, Integer, String, Date
from backend.database import Base


class AcademicTask(Base):
    __tablename__ = "academic_tasks"

    id       = Column(Integer, primary_key=True, index=True)
    title    = Column(String, nullable=False)
    due_date = Column(Date, nullable=False)
    link     = Column(String, nullable=True)
    type     = Column(String, nullable=False)   # LEC | LAB | Task | AOL | Mentor | FP
    column   = Column(String, nullable=False)   # quiz | aol | mentor