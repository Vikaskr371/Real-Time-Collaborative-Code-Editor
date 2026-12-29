
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Code(Base):
    __tablename__ = "codes"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    room_id = Column(
        Integer,
        ForeignKey("rooms.id"),
        nullable=False,
        unique=True,
        index=True
    )

    language = Column(
        String(50),
        nullable=False,
        default="python"
    )

    code = Column(
        Text,
        nullable=False,
        default=""
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
