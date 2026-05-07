from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from models.database import Base


class DefectType(str, enum.Enum):
    transverse_patch = "Transverse Patch"
    longitudinal_patch = "Longitudinal Patch"
    transverse_crack = "Transverse Crack"
    longitudinal_crack = "Longitudinal Crack"
    manhole_cover = "Manhole Cover"
    pothole = "Pothole"
    alligator_crack = "Alligator Crack"


class DefectStatus(str, enum.Enum):
    pending = "pending"
    assigned = "assigned"
    repairing = "repairing"
    repaired = "repaired"
    verified = "verified"


class SeverityLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Defect(Base):
    __tablename__ = "defects"

    id = Column(Integer, primary_key=True, index=True)
    defect_type = Column(Enum(DefectType), nullable=False)
    status = Column(Enum(DefectStatus), default=DefectStatus.pending, nullable=False)
    severity = Column(Enum(SeverityLevel), default=SeverityLevel.medium, nullable=False)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(String(500), nullable=True)
    district = Column(String(100), nullable=True)

    confidence = Column(Float, nullable=True)
    image_path = Column(String(500), nullable=True)
    annotated_image_path = Column(String(500), nullable=True)
    detection_boxes = Column(JSON, nullable=True)

    description = Column(Text, nullable=True)
    source = Column(String(50), default="ai_detection")

    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reporter = relationship("User", back_populates="defects", foreign_keys=[reporter_id])

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    repaired_at = Column(DateTime, nullable=True)

    repair_image_path = Column(String(500), nullable=True)
    repair_notes = Column(Text, nullable=True)

    tasks = relationship("Task", back_populates="defect")
