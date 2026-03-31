from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid
from app.models.patch import PatchSeverity, PatchCategory, PatchStatus


class PatchCVEOut(BaseModel):
    cve_id: str
    cvss_score: Optional[float]
    model_config = {"from_attributes": True}


class PatchBase(BaseModel):
    patch_uid: str
    title: str
    description: Optional[str] = None
    severity: PatchSeverity = PatchSeverity.MEDIUM
    category: PatchCategory = PatchCategory.UPDATE
    vendor: str
    product: Optional[str] = None
    product_version: Optional[str] = None
    platform: Optional[str] = None
    cvss_score: Optional[float] = None
    exploit_available: bool = False
    actively_exploited: bool = False
    reboot_required: bool = False
    release_date: Optional[datetime] = None


class PatchCreate(PatchBase):
    cve_ids: Optional[List[str]] = []
    download_url: Optional[str] = None
    file_size_bytes: Optional[int] = None
    checksum_sha256: Optional[str] = None


class PatchUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[PatchSeverity] = None
    exploit_available: Optional[bool] = None
    actively_exploited: Optional[bool] = None
    is_active: Optional[bool] = None


class PatchOut(PatchBase):
    id: uuid.UUID
    cves: List[PatchCVEOut] = []
    file_size_bytes: Optional[int]
    superseded_by: Optional[str]
    is_active: bool
    created_at: datetime
    model_config = {"from_attributes": True}


class AssetPatchOut(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    patch: PatchOut
    status: PatchStatus
    detected_at: datetime
    installed_at: Optional[datetime]
    model_config = {"from_attributes": True}


class PatchStatsOut(BaseModel):
    total: int
    by_severity: dict
    by_category: dict
    exploit_available: int
    actively_exploited: int
    critical_missing: int
