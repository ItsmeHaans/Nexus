from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class GameCreate(BaseModel):
    title       : str
    launch_path : Optional[str] = None
    bg          : Optional[str] = None   # base64 data URL
    logo        : Optional[str] = None   # base64 data URL
    sort_order  : Optional[int] = 0


class GameUpdate(BaseModel):
    title       : Optional[str] = None
    launch_path : Optional[str] = None
    bg          : Optional[str] = None
    logo        : Optional[str] = None
    sort_order  : Optional[int] = None


class GameOut(BaseModel):
    id          : int
    title       : str
    launch_path : Optional[str]
    bg          : Optional[str]
    logo        : Optional[str]
    sort_order  : int
    created_at  : datetime

    class Config:
        from_attributes = True