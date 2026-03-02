from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Time, Enum
from sqlalchemy.sql import func
import enum
from backend.database import Base

class RoutineFreq(str, enum.Enum):
    daily   = "daily"
    weekly  = "weekly"
    monthly = "monthly"

class Routine(Base):
    __tablename__ = "routines"
    id          = Column(Integer, primary_key=True, index=True)
    title       = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    frequency   = Column(Enum(RoutineFreq), default=RoutineFreq.daily)
    time_of_day = Column(Time, nullable=True)
    is_active   = Column(Boolean, default=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
