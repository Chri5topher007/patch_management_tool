import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Integer, Float, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base
import enum
from sqlalchemy import Enum as SAEnum


class OSType(str, enum.Enum):
    WINDOWS = "windows"
    LINUX = "linux"
    MACOS = "macos"
    UNKNOWN = "unknown"


class AssetStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"
    DECOMMISSIONED = "decommissioned"


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hostname: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, index=True)  # supports IPv6
    mac_address: Mapped[str] = mapped_column(String(17), nullable=True)
    fqdn: Mapped[str] = mapped_column(String(255), nullable=True)

    os_type: Mapped[OSType] = mapped_column(SAEnum(OSType), default=OSType.UNKNOWN)
    os_name: Mapped[str] = mapped_column(String(255), nullable=True)      # e.g. "Windows Server 2022"
    os_version: Mapped[str] = mapped_column(String(100), nullable=True)   # e.g. "21H2"
    os_build: Mapped[str] = mapped_column(String(100), nullable=True)
    architecture: Mapped[str] = mapped_column(String(20), nullable=True)  # x86_64, arm64

    # Hardware
    cpu: Mapped[str] = mapped_column(String(255), nullable=True)
    ram_gb: Mapped[float] = mapped_column(Float, nullable=True)
    disk_gb: Mapped[float] = mapped_column(Float, nullable=True)

    # Agent
    agent_version: Mapped[str] = mapped_column(String(50), nullable=True)
    agent_installed: Mapped[bool] = mapped_column(Boolean, default=False)

    # Status
    status: Mapped[AssetStatus] = mapped_column(SAEnum(AssetStatus), default=AssetStatus.ONLINE)
    last_seen: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    last_scanned: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Organization
    department: Mapped[str] = mapped_column(String(100), nullable=True)
    location: Mapped[str] = mapped_column(String(100), nullable=True)
    owner: Mapped[str] = mapped_column(String(100), nullable=True)
    environment: Mapped[str] = mapped_column(String(50), nullable=True)  # prod, staging, dev
    criticality: Mapped[str] = mapped_column(String(20), default="medium")  # low, medium, high, critical

    # Compliance score (0-100)
    compliance_score: Mapped[float] = mapped_column(Float, default=0.0)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)

    # Extra metadata
    extra_data: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tags: Mapped[list["AssetTag"]] = relationship("AssetTag", back_populates="asset", cascade="all, delete-orphan")
    software: Mapped[list["AssetSoftware"]] = relationship("AssetSoftware", back_populates="asset", cascade="all, delete-orphan")
    asset_patches: Mapped[list["AssetPatch"]] = relationship("AssetPatch", back_populates="asset")
    vulnerabilities: Mapped[list["AssetVulnerability"]] = relationship("AssetVulnerability", back_populates="asset")
    deployment_assets: Mapped[list["DeploymentAsset"]] = relationship("DeploymentAsset", back_populates="asset")


class AssetTag(Base):
    __tablename__ = "asset_tags"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"))
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[str] = mapped_column(String(255), nullable=False)

    asset: Mapped[Asset] = relationship("Asset", back_populates="tags")


class AssetSoftware(Base):
    __tablename__ = "asset_software"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(100), nullable=True)
    vendor: Mapped[str] = mapped_column(String(255), nullable=True)
    install_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    install_path: Mapped[str] = mapped_column(Text, nullable=True)
    is_patch_eligible: Mapped[bool] = mapped_column(Boolean, default=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    asset: Mapped[Asset] = relationship("Asset", back_populates="software")
