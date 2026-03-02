from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime
from backend.models.client import StatusEnum, ProgressEnum
import re

def normalize_phone(phone: Optional[str]) -> Optional[str]:
    """Convert 08xx → 628xx, strip non-digits."""
    if not phone:
        return None
    digits = re.sub(r'\D', '', phone)
    if digits.startswith('0'):
        digits = '62' + digits[1:]
    elif not digits.startswith('62'):
        digits = '62' + digits
    return digits

class ClientCreate(BaseModel):
    name:     str
    phone:    Optional[str] = None
    status:   StatusEnum    = StatusEnum.contacted
    progress: ProgressEnum  = ProgressEnum.no_progress
    deadline: Optional[datetime] = None

    @field_validator('phone', mode='before')
    @classmethod
    def clean_phone(cls, v):
        return normalize_phone(v)

class ClientUpdate(BaseModel):
    name:       Optional[str]          = None
    phone:      Optional[str]          = None
    status:     Optional[StatusEnum]   = None
    progress:   Optional[ProgressEnum] = None
    deadline:   Optional[datetime]     = None
    sort_order: Optional[int]          = None

    @field_validator('phone', mode='before')
    @classmethod
    def clean_phone(cls, v):
        return normalize_phone(v)

class ClientOut(BaseModel):
    id:         int
    name:       str
    phone:      Optional[str]
    status:     StatusEnum
    progress:   ProgressEnum
    deadline:   Optional[datetime]
    sort_order: int

    class Config:
        from_attributes = True

class ReorderItem(BaseModel):
    id:         int
    sort_order: int

class ReorderRequest(BaseModel):
    items: list[ReorderItem]