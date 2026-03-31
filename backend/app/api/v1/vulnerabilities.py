from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.vulnerability import Vulnerability, AssetVulnerability, VulnSeverity, VulnStatus
from app.schemas.vulnerability import VulnerabilityOut, VulnerabilityCreate, AssetVulnerabilityOut, VulnStatsOut
from app.schemas.common import PaginatedResponse
from app.core.deps import get_current_active_user
from typing import Optional
from datetime import datetime, timedelta
import uuid
import math

router = APIRouter()


@router.get("", response_model=PaginatedResponse[VulnerabilityOut])
async def list_vulnerabilities(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    severity: Optional[VulnSeverity] = Query(None),
    exploit_available: Optional[bool] = Query(None),
    patch_available: Optional[bool] = Query(None),
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Vulnerability)
    if search:
        query = query.where(
            or_(Vulnerability.cve_id.ilike(f"%{search}%"), Vulnerability.title.ilike(f"%{search}%"))
        )
    if severity:
        query = query.where(Vulnerability.severity == severity)
    if exploit_available is not None:
        query = query.where(Vulnerability.exploit_available == exploit_available)
    if patch_available is not None:
        query = query.where(Vulnerability.patch_available == patch_available)

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar()
    result = await db.execute(
        query.order_by(Vulnerability.cvss_v3_score.desc().nullslast())
        .offset((page - 1) * page_size).limit(page_size)
    )
    vulns = result.scalars().all()
    return PaginatedResponse(
        items=[VulnerabilityOut.model_validate(v) for v in vulns],
        total=total, page=page, page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 1,
    )


@router.post("", response_model=VulnerabilityOut, status_code=201)
async def create_vulnerability(
    body: VulnerabilityCreate,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(select(Vulnerability).where(Vulnerability.cve_id == body.cve_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="CVE already exists")
    vuln = Vulnerability(**body.model_dump())
    db.add(vuln)
    await db.commit()
    await db.refresh(vuln)
    return vuln


@router.get("/stats", response_model=VulnStatsOut)
async def get_vuln_stats(
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total = (await db.execute(select(func.count(Vulnerability.id)))).scalar()
    open_count = (await db.execute(
        select(func.count(AssetVulnerability.id)).where(AssetVulnerability.status == VulnStatus.OPEN)
    )).scalar()
    sev_rows = (await db.execute(
        select(Vulnerability.severity, func.count(Vulnerability.id)).group_by(Vulnerability.severity)
    )).all()
    exploit_count = (await db.execute(
        select(func.count(Vulnerability.id)).where(Vulnerability.exploit_available == True)
    )).scalar()
    active_exploit = (await db.execute(
        select(func.count(Vulnerability.id)).where(Vulnerability.actively_exploited == True)
    )).scalar()
    month_ago = datetime.utcnow() - timedelta(days=30)
    patched_month = (await db.execute(
        select(func.count(AssetVulnerability.id)).where(
            AssetVulnerability.status == VulnStatus.PATCHED,
            AssetVulnerability.resolved_at >= month_ago,
        )
    )).scalar()
    return VulnStatsOut(
        total=total, open=open_count,
        by_severity={r[0].value: r[1] for r in sev_rows},
        exploit_available=exploit_count, actively_exploited=active_exploit,
        patched_this_month=patched_month,
    )


@router.get("/{vuln_id}", response_model=VulnerabilityOut)
async def get_vulnerability(
    vuln_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Vulnerability).where(Vulnerability.id == vuln_id))
    vuln = result.scalar_one_or_none()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")
    return vuln


@router.get("/{vuln_id}/affected-assets", response_model=list[AssetVulnerabilityOut])
async def get_affected_assets(
    vuln_id: uuid.UUID,
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AssetVulnerability)
        .options(selectinload(AssetVulnerability.vulnerability))
        .where(AssetVulnerability.vulnerability_id == vuln_id)
    )
    return result.scalars().all()


@router.post("/fetch-nvd")
async def fetch_nvd_data(
    cve_id: str = Query(...),
    _: User = Depends(get_current_active_user),
):
    from app.workers.scan_tasks import fetch_cve_task
    fetch_cve_task.delay(cve_id)
    return {"message": f"Fetching CVE data for {cve_id}"}
