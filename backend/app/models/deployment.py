import uuid
import enum
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class DeploymentStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PARTIALLY_COMPLETED = "partially_completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"


class DeploymentPhase(str, enum.Enum):
    PILOT = "pilot"
    STAGING = "staging"
    PRODUCTION = "production"


class RebootPolicy(str, enum.Enum):
    NEVER = "never"
    IF_REQUIRED = "if_required"
    ALWAYS = "always"
    SCHEDULE = "schedule"


class AssetDeploymentStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    ROLLED_BACK = "rolled_back"


class Deployment(Base):
    __tablename__ = "deployments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(30), default=DeploymentStatus.DRAFT.value)
    phase: Mapped[str] = mapped_column(String(20), default=DeploymentPhase.PRODUCTION.value)

    scheduled_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    requires_approval: Mapped[bool] = mapped_column(Boolean, default=True)
    approved_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    approval_notes: Mapped[str] = mapped_column(Text, nullable=True)

    reboot_policy: Mapped[str] = mapped_column(String(20), default=RebootPolicy.IF_REQUIRED.value)
    reboot_schedule: Mapped[str] = mapped_column(String(100), nullable=True)
    maintenance_window: Mapped[str] = mapped_column(String(100), nullable=True)

    rollback_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    rollback_on_failure: Mapped[bool] = mapped_column(Boolean, default=False)
    rollback_threshold_percent: Mapped[int] = mapped_column(Integer, default=20)

    notify_on_start: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_on_complete: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_on_failure: Mapped[bool] = mapped_column(Boolean, default=True)
    notification_emails: Mapped[str] = mapped_column(Text, default="[]")

    total_assets: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    pending_count: Mapped[int] = mapped_column(Integer, default=0)

    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    created_by_user: Mapped["User"] = relationship("User", foreign_keys=[created_by], back_populates="deployments")
    deployment_assets: Mapped[list["DeploymentAsset"]] = relationship("DeploymentAsset", back_populates="deployment", cascade="all, delete-orphan")
    results: Mapped[list["DeploymentResult"]] = relationship("DeploymentResult", back_populates="deployment", cascade="all, delete-orphan")


class DeploymentAsset(Base):
    __tablename__ = "deployment_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    deployment_id: Mapped[str] = mapped_column(String(36), ForeignKey("deployments.id", ondelete="CASCADE"), index=True)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    patch_id: Mapped[str] = mapped_column(String(36), ForeignKey("patches.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=AssetDeploymentStatus.PENDING.value)

    deployment: Mapped[Deployment] = relationship("Deployment", back_populates="deployment_assets")
    asset: Mapped["Asset"] = relationship("Asset", back_populates="deployment_assets")
    patch: Mapped["Patch"] = relationship("Patch", back_populates="deployment_items")


class DeploymentResult(Base):
    __tablename__ = "deployment_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    deployment_id: Mapped[str] = mapped_column(String(36), ForeignKey("deployments.id", ondelete="CASCADE"), index=True)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    patch_id: Mapped[str] = mapped_column(String(36), ForeignKey("patches.id", ondelete="CASCADE"), nullable=True)

    status: Mapped[str] = mapped_column(String(20), default=AssetDeploymentStatus.PENDING.value)
    exit_code: Mapped[int] = mapped_column(Integer, nullable=True)
    output: Mapped[str] = mapped_column(Text, nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    deployment: Mapped[Deployment] = relationship("Deployment", back_populates="results")
