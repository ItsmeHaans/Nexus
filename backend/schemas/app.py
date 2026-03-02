from pydantic import BaseModel
from typing import Optional, Literal
from datetime import datetime

class AppCreate(BaseModel):
    name       : str
    app_type   : Literal['local', 'web'] = 'local'
    exec_path  : Optional[str] = None
    url        : Optional[str] = None
    image      : Optional[str] = None
    sort_order : Optional[int] = 0

class AppUpdate(BaseModel):
    name       : Optional[str] = None
    app_type   : Optional[Literal['local', 'web']] = None
    exec_path  : Optional[str] = None
    url        : Optional[str] = None
    image      : Optional[str] = None
    sort_order : Optional[int] = None

class AppOut(BaseModel):
    id         : int
    name       : str
    app_type   : str
    exec_path  : Optional[str]
    url        : Optional[str]
    image      : Optional[str]
    sort_order : int
    created_at : datetime

    class Config:
        from_attributes = True