from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EvidenceAuditLog(Base):
    __tablename__ = "evidence_audit_logs"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    evidence_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("evidences.id"),
        nullable=False,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    details: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    ip_address: Mapped[str | None] = mapped_column(
        String(45),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    previous_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True
    )

    record_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=False
    ) 

    record_snapshot: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
)   