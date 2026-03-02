from sqlalchemy import Column, Integer, String, DateTime, Enum as SAEnum
from sqlalchemy.orm import relationship
from backend.database import Base
import enum

class StatusEnum(str, enum.Enum):
    contacted   = "Contacted"
    allowed     = "Allowed"
    sent        = "Sent"
    reviewed    = "Reviewed"
    negotiation = "Negotiation"
    accepted    = "Accepted"
    rejected    = "Rejected"

class ProgressEnum(str, enum.Enum):
    no_progress  = "No Progress"
    in_progress  = "In Progress"
    web_done     = "Web Done"
    demo_done    = "Demo Done"
    sent         = "Sent"

class Client(Base):
    __tablename__ = "clients"

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String, nullable=False)
    phone      = Column(String, nullable=True)          # WA number, stored as 62xxx
    status     = Column(SAEnum(StatusEnum), default=StatusEnum.contacted, nullable=False)
    progress   = Column(SAEnum(ProgressEnum), default=ProgressEnum.no_progress, nullable=False)
    deadline   = Column(DateTime, nullable=True)        # optional date
    sort_order = Column(Integer, default=0, nullable=False)  # for drag-drop ordering

    # Relationship — matches backref in Task model
    tasks = relationship("Task", back_populates="client", cascade="all, delete-orphan")