from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CodeAppBase(BaseModel):
    name: str
    lane: str  # design | code | demo | deploy
    icon_path: Optional[str] = None
    launch_type: str = "web"  # web | path | shortcut
    launch_target: str
    position: int = 0

class CodeAppCreate(CodeAppBase):
    pass

class CodeAppUpdate(BaseModel):
    name: Optional[str] = None
    lane: Optional[str] = None
    icon_path: Optional[str] = None
    launch_type: Optional[str] = None
    launch_target: Optional[str] = None
    position: Optional[int] = None

class CodeAppOut(CodeAppBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True