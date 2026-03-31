from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.patch import Patch, PatchCVE, AssetPatch, PatchSeverity, PatchCategory
from app.schemas.patch import PatchOut, PatchCreate, PatchUpdate, PatchStatsOut, AssetPatchOut
from app.schemas.common import PaginatedResponse
from app.core.deps import get_current_active_user
from typing import Optional
import uuid
import math

router = APIRouter()


@router.get("", response_model=PaginatedResponse[PatchOut])
async def list_patches(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    severity: Optional[PatchSeverity] = Query(None),
    category: Optional[PatchCategory] = Query(None),
    vendor: Optional[str] = Query(None),
    platform: Optional[str] = Query(None),
    exploit_available: Optional[bool] = Query(None),
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Patch).options(selectinload(Patch.cves)).where(Patch.is_active == True)
    if search:
        query = query.where(or_(Patch.title.ilike(f"%{search}%"), Patch.patch_uid.ilike(f"%{search}%")))
    if severity:
        query = query.where(Patch.severity == severity)
    if category:
        query = query.where(Patch.category == category)
    if vendor:
        query = query.where(Patch.vendor.ilike(f"%{vendor}%"))
    if platform:
        query = query.where(Patch.platform == platform)
    if exploit_available is not None:
        query = query.where(Patch.exploit_available == exploit_available)

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar()
    result = await db.execute(query.order_by(Patch.release_date.desc()).offset((page - 1) * page_size).limit(page_size))
    patches = result.scalars().all()
    return PaginatedResponse(
        items=[PatchOut.model_validate(p) for p in patches],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 1,
    )


@router.post("", response_model=PatchOut, status_code=201)
async def create_patch(
    body: PatchCreate,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(select(Patch).where(Patch.patch_uid == body.patch_uid))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Patch UID already exists")
    patch = Patch(**body.model_dump(exclude={"cve_ids"}))
    if body.cve_ids:
        patch.cves = [PatchCVE(cve_id=cve) for cve in body.cve_ids]
    db.add(patch)
    await db.commit()
    await db.refresh(patch)
    return patch


@router.get("/stats", response_model=PatchStatsOut)
async def get_patch_stats(
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total = (await db.execute(select(func.count(Patch.id)).where(Patch.is_active == True))).scalar()
    sev_rows = (await db.execute(
        select(Patch.severity, func.count(Patch.id)).where(Patch.is_active == True).group_by(Patch.severity)
    )).all()
    cat_rows = (await db.execute(
        select(Patch.category, func.count(Patch.id)).where(Patch.is_active == True).group_by(Patch.category)
    )).all()
    exploit_count = (await db.execute(
        select(func.count(Patch.id)).where(Patch.exploit_available == True)
    )).scalar()
    active_exploit_count = (await db.execute(
        select(func.count(Patch.id)).where(Patch.actively_exploited == True)
    )).scalar()
    critical_missing = (await db.execute(
        select(func.count(AssetPatch.id)).where(
            AssetPatch.status == "missing",
            AssetPatch.patch_id.in_(
                select(Patch.id).where(Patch.severity == PatchSeverity.CRITICAL)
            )
        )
    )).scalar()

    return PatchStatsOut(
        total=total,
        by_severity={r[0].value: r[1] for r in sev_rows},
        by_category={r[0].value: r[1] for r in cat_rows},
        exploit_available=exploit_count,
        actively_exploited=active_exploit_count,
        critical_missing=critical_missing,
    )


@router.get("/{patch_id}", response_model=PatchOut)
async def get_patch(
    patch_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Patch).options(selectinload(Patch.cves)).where(Patch.id == patch_id)
    )
    patch = result.scalar_one_or_none()
    if not patch:
        raise HTTPException(status_code=404, detail="Patch not found")
    return patch


@router.patch("/{patch_id}", response_model=PatchOut)
async def update_patch(
    patch_id: uuid.UUID,
    body: PatchUpdate,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Patch).where(Patch.id == patch_id))
    patch = result.scalar_one_or_none()
    if not patch:
        raise HTTPException(status_code=404, detail="Patch not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(patch, field, value)
    await db.commit()
    await db.refresh(patch)
    return patch


@router.get("/{patch_id}/affected-assets", response_model=list[AssetPatchOut])
async def get_affected_assets(
    patch_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AssetPatch)
        .options(selectinload(AssetPatch.patch))
        .where(AssetPatch.patch_id == patch_id)
    )
    return result.scalars().all()


@router.post("/sync")
async def sync_patches(
    _: User = Depends(get_current_active_user),
):
    from app.workers.patch_tasks import sync_patches_task
    sync_patches_task.delay()
    return {"message": "Patch sync triggered"}
