from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid
from app.models.deployment import DeploymentStatus, DeploymentPhase, RebootPolicy, AssetDeploymentStatus


class DeploymentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    patch_ids: List[uuid.UUID]
    asset_ids: List[uuid.UUID]
    phase: DeploymentPhase = DeploymentPhase.PRODUCTION
    scheduled_at: Optional[datetime] = None
    requires_approval: bool = True
    reboot_policy: RebootPolicy = RebootPolicy.IF_REQUIRED
    rollback_enabled: bool = True
    rollback_on_failure: bool = False
    rollback_threshold_percent: int = 20
    notify_on_start: bool = True
    notify_on_complete: bool = True
    notify_on_failure: bool = True
    notification_emails: List[str] = []


class DeploymentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    reboot_policy: Optional[RebootPolicy] = None
    notification_emails: Optional[List[str]] = None


class DeploymentApproval(BaseModel):
    approved: bool
    notes: Optional[str] = None


class DeploymentResultOut(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    patch_id: Optional[uuid.UUID]
    status: AssetDeploymentStatus
    exit_code: Optional[int]
    output: Optional[str]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    model_config = {"from_attributes": True}


class DeploymentOut(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    status: DeploymentStatus
    phase: DeploymentPhase
    scheduled_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    requires_approval: bool
    approved_by: Optional[uuid.UUID]
    approved_at: Optional[datetime]
    reboot_policy: RebootPolicy
    rollback_enabled: bool
    total_assets: int
    success_count: int
    failed_count: int
    pending_count: int
    created_by: Optional[uuid.UUID]
    created_at: datetime
    model_config = {"from_attributes": True}


class DeploymentDetailOut(DeploymentOut):
    results: List[DeploymentResultOut] = []
