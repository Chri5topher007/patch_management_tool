import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)   # e.g. "CREATE", "UPDATE", "DELETE", "DEPLOY"
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # "patch", "asset", "deployment"
    resource_id: Mapped[str] = mapped_column(String(100), nullable=True)
    resource_name: Mapped[str] = mapped_column(String(255), nullable=True)

    details: Mapped[dict] = mapped_column(JSON, default=dict)  # before/after state, extra info
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(20), default="success")  # success, failure
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    user: Mapped["User"] = relationship("User", back_populates="audit_logs")
