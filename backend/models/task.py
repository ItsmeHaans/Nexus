from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id    = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    date  = Column(String(10), nullable=False)   # YYYY-MM-DD
    link  = Column(Text, nullable=True)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)  # 🔥 FIX

    client = relationship("Client", back_populates="tasks")