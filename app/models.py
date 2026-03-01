"""
Database models using SQLAlchemy.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from app.database import Base


class ImageAnalysis(Base):
    """Record of each analyzed image."""

    __tablename__ = "image_analyses"

    id = Column(Integer, primary_key=True, index=True)
    image_filename = Column(String(255), nullable=False)
    image_path = Column(String(512), nullable=False)
    main_object = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    language = Column(String(10), nullable=False, default="es")
    provider = Column(String(50), nullable=False)
    model_used = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "image_filename": self.image_filename,
            "image_path": self.image_path,
            "main_object": self.main_object,
            "description": self.description,
            "language": self.language,
            "provider": self.provider,
            "model_used": self.model_used,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
