import uuid
import enum
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Integer, Float, JSON, BigInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy import Enum as SAEnum
from app.database import Base


class PatchSeverity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"


class PatchCategory(str, enum.Enum):
    SECURITY = "security"
    CRITICAL_UPDATE = "critical_update"
    UPDATE = "update"
    FEATURE_PACK = "feature_pack"
    SERVICE_PACK = "service_pack"
    DEFINITION = "definition"
    TOOL = "tool"
    DRIVER = "driver"


class PatchStatus(str, enum.Enum):
    MISSING = "missing"
    INSTALLED = "installed"
    FAILED = "failed"
    EXCLUDED = "excluded"
    PENDING = "pending"
    NOT_APPLICABLE = "not_applicable"


class Patch(Base):
    __tablename__ = "patches"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patch_uid: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)  # e.g. KB5034441
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    severity: Mapped[PatchSeverity] = mapped_column(SAEnum(PatchSeverity), default=PatchSeverity.MEDIUM)
    category: Mapped[PatchCategory] = mapped_column(SAEnum(PatchCategory), default=PatchCategory.UPDATE)

    vendor: Mapped[str] = mapped_column(String(255), nullable=False, index=True)   # Microsoft, Canonical, etc.
    product: Mapped[str] = mapped_column(String(255), nullable=True)
    product_version: Mapped[str] = mapped_column(String(100), nullable=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=True)  # windows, linux, macos

    # Patch file info
    download_url: Mapped[str] = mapped_column(Text, nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=True)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=True)

    # Dates
    release_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    expiry_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Risk
    cvss_score: Mapped[float] = mapped_column(Float, nullable=True)
    exploit_available: Mapped[bool] = mapped_column(Boolean, default=False)
    actively_exploited: Mapped[bool] = mapped_column(Boolean, default=False)

    # Reboot required
    reboot_required: Mapped[bool] = mapped_column(Boolean, default=False)

    # Supersedence
    superseded_by: Mapped[str] = mapped_column(String(100), nullable=True)  # patch_uid of newer patch

    # Raw metadata from vendor
    raw_metadata: Mapped[dict] = mapped_column(JSON, default=dict)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    cves: Mapped[list["PatchCVE"]] = relationship("PatchCVE", back_populates="patch", cascade="all, delete-orphan")
    asset_patches: Mapped[list["AssetPatch"]] = relationship("AssetPatch", back_populates="patch")
    deployment_items: Mapped[list["DeploymentAsset"]] = relationship("DeploymentAsset", back_populates="patch")


class PatchCVE(Base):
    __tablename__ = "patch_cves"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("patches.id", ondelete="CASCADE"), index=True)
    cve_id: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # e.g. CVE-2024-1234
    cvss_score: Mapped[float] = mapped_column(Float, nullable=True)
    cvss_vector: Mapped[str] = mapped_column(String(100), nullable=True)

    patch: Mapped[Patch] = relationship("Patch", back_populates="cves")


class AssetPatch(Base):
    """Tracks the patch status per asset."""
    __tablename__ = "asset_patches"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    patch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("patches.id", ondelete="CASCADE"), index=True)
    status: Mapped[PatchStatus] = mapped_column(SAEnum(PatchStatus), default=PatchStatus.MISSING)

    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    installed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    failed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    failure_reason: Mapped[str] = mapped_column(Text, nullable=True)

    # Relationships
    asset: Mapped["Asset"] = relationship("Asset", back_populates="asset_patches")
    patch: Mapped[Patch] = relationship("Patch", back_populates="asset_patches")
