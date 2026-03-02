from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from backend.database import Base


class Game(Base):
    __tablename__ = "games"

    id         = Column(Integer, primary_key=True, index=True)
    title      = Column(String(120), nullable=False)
    launch_path = Column(String(512), nullable=True)   # .lnk / .exe path
    bg         = Column(Text, nullable=True)            # base64 data URL
    logo       = Column(Text, nullable=True)            # base64 data URL
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())