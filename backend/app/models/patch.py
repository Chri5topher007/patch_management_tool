import uuid
import enum
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Float, BigInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship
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

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patch_uid: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    severity: Mapped[str] = mapped_column(String(20), default=PatchSeverity.MEDIUM.value)
    category: Mapped[str] = mapped_column(String(30), default=PatchCategory.UPDATE.value)

    vendor: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    product: Mapped[str] = mapped_column(String(255), nullable=True)
    product_version: Mapped[str] = mapped_column(String(100), nullable=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=True)

    download_url: Mapped[str] = mapped_column(Text, nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=True)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=True)

    release_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    expiry_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    cvss_score: Mapped[float] = mapped_column(Float, nullable=True)
    exploit_available: Mapped[bool] = mapped_column(Boolean, default=False)
    actively_exploited: Mapped[bool] = mapped_column(Boolean, default=False)
    reboot_required: Mapped[bool] = mapped_column(Boolean, default=False)
    superseded_by: Mapped[str] = mapped_column(String(100), nullable=True)

    raw_metadata: Mapped[str] = mapped_column(Text, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    cves: Mapped[list["PatchCVE"]] = relationship("PatchCVE", back_populates="patch", cascade="all, delete-orphan")
    asset_patches: Mapped[list["AssetPatch"]] = relationship("AssetPatch", back_populates="patch")
    deployment_items: Mapped[list["DeploymentAsset"]] = relationship("DeploymentAsset", back_populates="patch")


class PatchCVE(Base):
    __tablename__ = "patch_cves"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patch_id: Mapped[str] = mapped_column(String(36), ForeignKey("patches.id", ondelete="CASCADE"), index=True)
    cve_id: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    cvss_score: Mapped[float] = mapped_column(Float, nullable=True)
    cvss_vector: Mapped[str] = mapped_column(String(100), nullable=True)

    patch: Mapped[Patch] = relationship("Patch", back_populates="cves")


class AssetPatch(Base):
    __tablename__ = "asset_patches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    patch_id: Mapped[str] = mapped_column(String(36), ForeignKey("patches.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=PatchStatus.MISSING.value)

    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    installed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    failed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    failure_reason: Mapped[str] = mapped_column(Text, nullable=True)

    asset: Mapped["Asset"] = relationship("Asset", back_populates="asset_patches")
    patch: Mapped[Patch] = relationship("Patch", back_populates="asset_patches")
