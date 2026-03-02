from __future__ import annotations
from pydantic import BaseModel, field_validator
from typing import Optional
import re


class TaskBase(BaseModel):
    title : str
    date  : str          # 'YYYY-MM-DD'
    link  : Optional[str] = None

    @field_validator('date')
    @classmethod
    def check_date(cls, v: str) -> str:
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', v):
            raise ValueError('date must be YYYY-MM-DD')
        return v

    @field_validator('link', mode='before')
    @classmethod
    def blank_link(cls, v):
        # frontend kadang kirim "" — ubah jadi None
        return None if v == '' else v


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title : Optional[str] = None
    date  : Optional[str] = None
    link  : Optional[str] = None

    @field_validator('date')
    @classmethod
    def check_date(cls, v):
        if v and not re.match(r'^\d{4}-\d{2}-\d{2}$', v):
            raise ValueError('date must be YYYY-MM-DD')
        return v

    @field_validator('link', mode='before')
    @classmethod
    def blank_link(cls, v):
        return None if v == '' else v


class TaskOut(TaskBase):
    id: int
    model_config = {"from_attributes": True}