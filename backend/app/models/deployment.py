import uuid
import enum
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Enum as SAEnum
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

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    status: Mapped[DeploymentStatus] = mapped_column(SAEnum(DeploymentStatus), default=DeploymentStatus.DRAFT)
    phase: Mapped[DeploymentPhase] = mapped_column(SAEnum(DeploymentPhase), default=DeploymentPhase.PRODUCTION)

    # Scheduling
    scheduled_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Approval
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=True)
    approved_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    approval_notes: Mapped[str] = mapped_column(Text, nullable=True)

    # Configuration
    reboot_policy: Mapped[RebootPolicy] = mapped_column(SAEnum(RebootPolicy), default=RebootPolicy.IF_REQUIRED)
    reboot_schedule: Mapped[str] = mapped_column(String(100), nullable=True)  # cron expression
    maintenance_window: Mapped[str] = mapped_column(String(100), nullable=True)  # cron expression

    # Rollback
    rollback_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    rollback_on_failure: Mapped[bool] = mapped_column(Boolean, default=False)
    rollback_threshold_percent: Mapped[int] = mapped_column(Integer, default=20)  # rollback if >20% fail

    # Notifications
    notify_on_start: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_on_complete: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_on_failure: Mapped[bool] = mapped_column(Boolean, default=True)
    notification_emails: Mapped[list] = mapped_column(JSON, default=list)

    # Progress tracking
    total_assets: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    pending_count: Mapped[int] = mapped_column(Integer, default=0)

    # Who created it
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    created_by_user: Mapped["User"] = relationship("User", foreign_keys=[created_by], back_populates="deployments")
    deployment_assets: Mapped[list["DeploymentAsset"]] = relationship("DeploymentAsset", back_populates="deployment", cascade="all, delete-orphan")
    results: Mapped[list["DeploymentResult"]] = relationship("DeploymentResult", back_populates="deployment", cascade="all, delete-orphan")


class DeploymentAsset(Base):
    """Associates a patch + asset within a deployment."""
    __tablename__ = "deployment_assets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    deployment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("deployments.id", ondelete="CASCADE"), index=True)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    patch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("patches.id", ondelete="CASCADE"), index=True)
    status: Mapped[AssetDeploymentStatus] = mapped_column(SAEnum(AssetDeploymentStatus), default=AssetDeploymentStatus.PENDING)

    deployment: Mapped[Deployment] = relationship("Deployment", back_populates="deployment_assets")
    asset: Mapped["Asset"] = relationship("Asset", back_populates="deployment_assets")
    patch: Mapped["Patch"] = relationship("Patch", back_populates="deployment_items")


class DeploymentResult(Base):
    __tablename__ = "deployment_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    deployment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("deployments.id", ondelete="CASCADE"), index=True)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    patch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("patches.id", ondelete="CASCADE"), nullable=True)

    status: Mapped[AssetDeploymentStatus] = mapped_column(SAEnum(AssetDeploymentStatus), default=AssetDeploymentStatus.PENDING)
    exit_code: Mapped[int] = mapped_column(Integer, nullable=True)
    output: Mapped[str] = mapped_column(Text, nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    deployment: Mapped[Deployment] = relationship("Deployment", back_populates="results")
