from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from backend.database import Base

class App(Base):
    __tablename__ = "apps"

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(120), nullable=False)
    app_type   = Column(String(10), default='local')   # 'local' | 'web'
    exec_path  = Column(String(512), nullable=True)
    url        = Column(String(2048), nullable=True)   # for web apps
    image      = Column(Text, nullable=True)            # base64 data URL
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())