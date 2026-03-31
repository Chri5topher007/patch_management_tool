from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.asset import Asset, AssetTag, AssetStatus, OSType
from app.schemas.asset import AssetOut, AssetCreate, AssetUpdate, AssetDetailOut, AssetStatsOut
from app.schemas.common import PaginatedResponse
from app.core.deps import get_current_active_user
from typing import Optional
import uuid
import math

router = APIRouter()


@router.get("", response_model=PaginatedResponse[AssetOut])
async def list_assets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    os_type: Optional[OSType] = Query(None),
    status: Optional[AssetStatus] = Query(None),
    criticality: Optional[str] = Query(None),
    environment: Optional[str] = Query(None),
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Asset).options(selectinload(Asset.tags))
    if search:
        query = query.where(
            or_(Asset.hostname.ilike(f"%{search}%"), Asset.ip_address.ilike(f"%{search}%"))
        )
    if os_type:
        query = query.where(Asset.os_type == os_type)
    if status:
        query = query.where(Asset.status == status)
    if criticality:
        query = query.where(Asset.criticality == criticality)
    if environment:
        query = query.where(Asset.environment == environment)

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar()
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    assets = result.scalars().all()
    return PaginatedResponse(
        items=[AssetOut.model_validate(a) for a in assets],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 1,
    )


@router.post("", response_model=AssetOut, status_code=201)
async def create_asset(
    body: AssetCreate,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    asset = Asset(**body.model_dump(exclude={"tags"}))
    if body.tags:
        asset.tags = [AssetTag(key=t["key"], value=t["value"]) for t in body.tags]
    db.add(asset)
    await db.commit()
    await db.refresh(asset)
    return asset


@router.get("/stats", response_model=AssetStatsOut)
async def get_asset_stats(
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total = (await db.execute(select(func.count(Asset.id)))).scalar()
    online = (await db.execute(select(func.count(Asset.id)).where(Asset.status == AssetStatus.ONLINE))).scalar()
    offline = (await db.execute(select(func.count(Asset.id)).where(Asset.status == AssetStatus.OFFLINE))).scalar()

    os_rows = (await db.execute(
        select(Asset.os_type, func.count(Asset.id)).group_by(Asset.os_type)
    )).all()
    crit_rows = (await db.execute(
        select(Asset.criticality, func.count(Asset.id)).group_by(Asset.criticality)
    )).all()
    avg_compliance = (await db.execute(select(func.avg(Asset.compliance_score)))).scalar() or 0.0
    avg_risk = (await db.execute(select(func.avg(Asset.risk_score)))).scalar() or 0.0

    return AssetStatsOut(
        total=total,
        online=online,
        offline=offline,
        by_os={r[0].value: r[1] for r in os_rows},
        by_criticality={r[0]: r[1] for r in crit_rows},
        avg_compliance_score=round(avg_compliance, 2),
        avg_risk_score=round(avg_risk, 2),
    )


@router.get("/{asset_id}", response_model=AssetDetailOut)
async def get_asset(
    asset_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Asset)
        .options(selectinload(Asset.tags), selectinload(Asset.software))
        .where(Asset.id == asset_id)
    )
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


@router.patch("/{asset_id}", response_model=AssetOut)
async def update_asset(
    asset_id: uuid.UUID,
    body: AssetUpdate,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(asset, field, value)
    await db.commit()
    await db.refresh(asset)
    return asset


@router.delete("/{asset_id}", status_code=204)
async def delete_asset(
    asset_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    await db.delete(asset)
    await db.commit()


@router.post("/{asset_id}/scan")
async def trigger_scan(
    asset_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    from app.workers.scan_tasks import scan_asset_task
    scan_asset_task.delay(str(asset_id))
    return {"message": f"Scan triggered for {asset.hostname}", "asset_id": str(asset_id)}
