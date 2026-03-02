from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class CodeApp(Base):
    __tablename__ = "code_apps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    lane = Column(String, nullable=False)  # design | code | demo | deploy
    icon_path = Column(String, nullable=True)   # local file path or URL to icon image
    launch_type = Column(String, nullable=False, default="web")  # web | path | shortcut
    launch_target = Column(String, nullable=False)  # URL, file path, or .lnk path
    position = Column(Integer, default=0)  # order within lane
    created_at = Column(DateTime, default=datetime.utcnow)