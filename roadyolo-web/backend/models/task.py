from sqlalchemy import Column, Integer, String, DateTime, Enum, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from models.database import Base


class TaskType(str, enum.Enum):
    inspection = "inspection"
    repair = "repair"


class TaskStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    task_type = Column(Enum(TaskType), default=TaskType.repair, nullable=False)
    status = Column(Enum(TaskStatus), default=TaskStatus.pending, nullable=False)

    defect_id = Column(Integer, ForeignKey("defects.id"), nullable=True)
    defect = relationship("Defect", back_populates="tasks")

    creator_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    assignee = relationship("User", back_populates="assigned_tasks", foreign_keys=[assignee_id])

    route_points = Column(JSON, nullable=True)
    district = Column(String(100), nullable=True)

    deadline = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    completion_image = Column(String(500), nullable=True)
    completion_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
