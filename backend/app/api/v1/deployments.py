from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.deployment import Deployment, DeploymentAsset, DeploymentResult, DeploymentStatus
from app.models.patch import Patch
from app.models.asset import Asset
from app.schemas.deployment import DeploymentOut, DeploymentCreate, DeploymentUpdate, DeploymentDetailOut, DeploymentApproval
from app.schemas.common import PaginatedResponse
from app.core.deps import get_current_active_user, require_role
from typing import Optional
import uuid
import math

router = APIRouter()


@router.get("", response_model=PaginatedResponse[DeploymentOut])
async def list_deployments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[DeploymentStatus] = Query(None),
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Deployment)
    if status:
        query = query.where(Deployment.status == status)
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar()
    result = await db.execute(
        query.order_by(Deployment.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    deployments = result.scalars().all()
    return PaginatedResponse(
        items=[DeploymentOut.model_validate(d) for d in deployments],
        total=total, page=page, page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 1,
    )


@router.post("", response_model=DeploymentOut, status_code=201)
async def create_deployment(
    body: DeploymentCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    # Validate patches exist
    patches = (await db.execute(select(Patch).where(Patch.id.in_(body.patch_ids)))).scalars().all()
    if len(patches) != len(body.patch_ids):
        raise HTTPException(status_code=400, detail="One or more patches not found")

    # Validate assets exist
    assets = (await db.execute(select(Asset).where(Asset.id.in_(body.asset_ids)))).scalars().all()
    if len(assets) != len(body.asset_ids):
        raise HTTPException(status_code=400, detail="One or more assets not found")

    deployment = Deployment(
        name=body.name,
        description=body.description,
        phase=body.phase,
        scheduled_at=body.scheduled_at,
        requires_approval=body.requires_approval,
        reboot_policy=body.reboot_policy,
        rollback_enabled=body.rollback_enabled,
        rollback_on_failure=body.rollback_on_failure,
        rollback_threshold_percent=body.rollback_threshold_percent,
        notify_on_start=body.notify_on_start,
        notify_on_complete=body.notify_on_complete,
        notify_on_failure=body.notify_on_failure,
        notification_emails=body.notification_emails,
        status=DeploymentStatus.PENDING_APPROVAL if body.requires_approval else DeploymentStatus.SCHEDULED,
        created_by=current_user.id,
        total_assets=len(assets) * len(patches),
        pending_count=len(assets) * len(patches),
    )

    # Create deployment asset+patch combinations
    deployment.deployment_assets = [
        DeploymentAsset(asset_id=asset.id, patch_id=patch.id)
        for asset in assets
        for patch in patches
    ]

    db.add(deployment)
    await db.commit()
    await db.refresh(deployment)
    return deployment


@router.get("/pending-approvals", response_model=list[DeploymentOut])
async def get_pending_approvals(
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Deployment).where(Deployment.status == DeploymentStatus.PENDING_APPROVAL)
    )
    return result.scalars().all()


@router.get("/{deployment_id}", response_model=DeploymentDetailOut)
async def get_deployment(
    deployment_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Deployment)
        .options(selectinload(Deployment.results))
        .where(Deployment.id == deployment_id)
    )
    deployment = result.scalar_one_or_none()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    return deployment


@router.patch("/{deployment_id}", response_model=DeploymentOut)
async def update_deployment(
    deployment_id: uuid.UUID,
    body: DeploymentUpdate,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Deployment).where(Deployment.id == deployment_id))
    deployment = result.scalar_one_or_none()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    if deployment.status not in [DeploymentStatus.DRAFT, DeploymentStatus.PENDING_APPROVAL, DeploymentStatus.SCHEDULED]:
        raise HTTPException(status_code=400, detail="Cannot update deployment in current state")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(deployment, field, value)
    await db.commit()
    await db.refresh(deployment)
    return deployment


@router.post("/{deployment_id}/approve", response_model=DeploymentOut)
async def approve_deployment(
    deployment_id: uuid.UUID,
    body: DeploymentApproval,
    current_user: User = Depends(require_role("admin", "operator")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Deployment).where(Deployment.id == deployment_id))
    deployment = result.scalar_one_or_none()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    if deployment.status != DeploymentStatus.PENDING_APPROVAL:
        raise HTTPException(status_code=400, detail="Deployment is not pending approval")

    from datetime import datetime
    if body.approved:
        deployment.status = DeploymentStatus.SCHEDULED
        deployment.approved_by = current_user.id
        deployment.approved_at = datetime.utcnow()
        deployment.approval_notes = body.notes
    else:
        deployment.status = DeploymentStatus.REJECTED
        deployment.approval_notes = body.notes

    await db.commit()
    await db.refresh(deployment)
    return deployment


@router.post("/{deployment_id}/execute")
async def execute_deployment(
    deployment_id: uuid.UUID,
    current_user: User = Depends(require_role("admin", "operator")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Deployment).where(Deployment.id == deployment_id))
    deployment = result.scalar_one_or_none()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    if deployment.status not in [DeploymentStatus.SCHEDULED, DeploymentStatus.APPROVED]:
        raise HTTPException(status_code=400, detail="Deployment must be scheduled or approved to execute")

    from app.workers.patch_tasks import execute_deployment_task
    execute_deployment_task.delay(str(deployment_id))
    return {"message": "Deployment execution started", "deployment_id": str(deployment_id)}


@router.post("/{deployment_id}/cancel", response_model=DeploymentOut)
async def cancel_deployment(
    deployment_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Deployment).where(Deployment.id == deployment_id))
    deployment = result.scalar_one_or_none()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    deployment.status = DeploymentStatus.CANCELLED
    await db.commit()
    await db.refresh(deployment)
    return deployment
