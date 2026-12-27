import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import QueueStatus, db_enum


class Queue(Base):
    __tablename__ = "queues"
    __table_args__ = (
        Index(
            "uq_queues_live_service",
            "service_id",
            unique=True,
            postgresql_where=text("status IN ('open', 'stopped')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    opened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    status: Mapped[QueueStatus] = mapped_column(db_enum(QueueStatus, "queue_status"))
    last_ticket: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    last_place: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    service_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("services.id", ondelete="CASCADE")
    )
