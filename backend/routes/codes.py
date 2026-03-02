# ─── models/code.py ───────────────────────────────────────────
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class CodeApp(Base):
    __tablename__ = "code_apps"

    id             = Column(Integer, primary_key=True, index=True)
    name           = Column(String,  nullable=False)
    lane           = Column(String,  nullable=False)       # design | code | demo | deploy | learn
    icon_b64       = Column(Text,    nullable=True)        # base64 DataURL (image/webp)
    launch_type    = Column(String,  nullable=False, default="web")   # web | path | shortcut
    launch_target  = Column(String,  nullable=False)
    position       = Column(Integer, default=0)
    created_at     = Column(DateTime, default=datetime.utcnow)


# ─── schemas/code.py ──────────────────────────────────────────
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CodeAppBase(BaseModel):
    name:          str
    lane:          str
    icon_b64:      Optional[str] = None
    launch_type:   str = "web"
    launch_target: str
    position:      int = 0

class CodeAppCreate(CodeAppBase):
    image: Optional[str] = None

    def get_icon(self) -> Optional[str]:
        return self.icon_b64 or self.image

class CodeAppUpdate(BaseModel):
    name:          Optional[str] = None
    lane:          Optional[str] = None
    icon_b64:      Optional[str] = None
    image:         Optional[str] = None
    launch_type:   Optional[str] = None
    launch_target: Optional[str] = None
    position:      Optional[int] = None

    def get_icon(self) -> Optional[str]:
        return self.icon_b64 or self.image

class CodeAppOut(BaseModel):
    id:            int
    name:          str
    lane:          str
    icon_b64:      Optional[str] = None
    image:         Optional[str] = None
    launch_type:   str
    launch_target: str
    position:      int
    created_at:    datetime

    class Config:
        from_attributes = True

    @classmethod
    def from_orm(cls, obj):
        out = super().from_orm(obj)
        out.image = obj.icon_b64
        return out


# ─── routers/code.py ──────────────────────────────────────────
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from backend.database import get_db
from backend.models.code import CodeApp
from backend.schemas.code import CodeAppCreate, CodeAppUpdate, CodeAppOut

router = APIRouter(prefix="/api/code", tags=["code"])

VALID_LANES = {"design", "code", "demo", "deploy", "learn"}


# ── GET all apps grouped by lane ──────────────────────────────
@router.get("/apps", response_model=dict)
def get_apps(db: Session = Depends(get_db)):
    apps = db.query(CodeApp).order_by(CodeApp.lane, CodeApp.position).all()
    grouped = {lane: [] for lane in ["design", "code", "demo", "deploy", "learn"]}
    for app in apps:
        if app.lane in grouped:
            grouped[app.lane].append(CodeAppOut.from_orm(app).dict())
    return grouped


# ── GET single app ─────────────────────────────────────────────
@router.get("/apps/{app_id}", response_model=CodeAppOut)
def get_app(app_id: int, db: Session = Depends(get_db)):
    app = db.query(CodeApp).filter(CodeApp.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    return CodeAppOut.from_orm(app)


# ── CREATE app ─────────────────────────────────────────────────
@router.post("/apps", response_model=CodeAppOut)
def create_app(data: CodeAppCreate, db: Session = Depends(get_db)):
    if data.lane not in VALID_LANES:
        raise HTTPException(status_code=400, detail=f"lane must be one of {VALID_LANES}")

    count   = db.query(CodeApp).filter(CodeApp.lane == data.lane).count()
    new_app = CodeApp(
        name          = data.name,
        lane          = data.lane,
        icon_b64      = data.get_icon(),
        launch_type   = data.launch_type,
        launch_target = data.launch_target,
        position      = data.position if data.position else count
    )
    db.add(new_app)
    db.commit()
    db.refresh(new_app)
    return CodeAppOut.from_orm(new_app)


# ── UPDATE app ─────────────────────────────────────────────────
@router.patch("/apps/{app_id}", response_model=CodeAppOut)
def update_app(app_id: int, data: CodeAppUpdate, db: Session = Depends(get_db)):
    app = db.query(CodeApp).filter(CodeApp.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    if data.lane and data.lane not in VALID_LANES:
        raise HTTPException(status_code=400, detail=f"lane must be one of {VALID_LANES}")

    if data.name          is not None: app.name          = data.name
    if data.lane          is not None: app.lane          = data.lane
    if data.launch_type   is not None: app.launch_type   = data.launch_type
    if data.launch_target is not None: app.launch_target = data.launch_target
    if data.position      is not None: app.position      = data.position

    new_icon = data.get_icon()
    if new_icon is not None:
        app.icon_b64 = new_icon

    db.commit()
    db.refresh(app)
    return CodeAppOut.from_orm(app)


# ── REORDER apps ───────────────────────────────────────────────
@router.post("/apps/reorder")
def reorder_apps(order: List[dict], db: Session = Depends(get_db)):
    for item in order:
        app = db.query(CodeApp).filter(CodeApp.id == item["id"]).first()
        if app:
            app.position = item["position"]
            if "lane" in item:
                app.lane = item["lane"]
    db.commit()
    return {"status": "ok"}


# ── DELETE app ─────────────────────────────────────────────────
@router.delete("/apps/{app_id}")
def delete_app(app_id: int, db: Session = Depends(get_db)):
    app = db.query(CodeApp).filter(CodeApp.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    db.delete(app)
    db.commit()
    return {"status": "deleted"}