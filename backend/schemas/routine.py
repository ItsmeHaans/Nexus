from pydantic import BaseModel
from typing import Optional
from datetime import datetime, time
from enum import Enum

class RoutineFreq(str, Enum):
    daily   = "daily"
    weekly  = "weekly"
    monthly = "monthly"

class RoutineBase(BaseModel):
    title:       str
    description: Optional[str]         = None
    frequency:   RoutineFreq           = RoutineFreq.daily
    time_of_day: Optional[time]        = None
    is_active:   bool                  = True

class RoutineCreate(RoutineBase):
    pass

class RoutineUpdate(BaseModel):
    title:       Optional[str]         = None
    description: Optional[str]         = None
    frequency:   Optional[RoutineFreq] = None
    time_of_day: Optional[time]        = None
    is_active:   Optional[bool]        = None

class RoutineOut(RoutineBase):
    id:         int
    created_at: datetime
    model_config = {"from_attributes": True}
