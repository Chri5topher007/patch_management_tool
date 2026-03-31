from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.user import User
from app.models.asset import Asset
from app.models.patch import AssetPatch
from app.models.vulnerability import AssetVulnerability, VulnStatus
from app.models.deployment import Deployment
from app.core.deps import get_current_active_user
from typing import Optional
from datetime import datetime
import io
import csv

router = APIRouter()


@router.get("/compliance")
async def export_compliance_report(
    format: str = Query("csv", enum=["csv", "json"]),
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    assets = (await db.execute(select(Asset))).scalars().all()

    if format == "json":
        data = [
            {
                "hostname": a.hostname,
                "ip_address": a.ip_address,
                "os_name": a.os_name,
                "compliance_score": a.compliance_score,
                "risk_score": a.risk_score,
                "status": a.status.value,
                "last_scanned": a.last_scanned.isoformat() if a.last_scanned else None,
            }
            for a in assets
        ]
        import json
        return StreamingResponse(
            io.BytesIO(json.dumps(data, indent=2).encode()),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=compliance_report.json"},
        )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Hostname", "IP Address", "OS", "Compliance Score", "Risk Score", "Status", "Last Scanned"])
    for a in assets:
        writer.writerow([
            a.hostname, a.ip_address, a.os_name or "",
            f"{a.compliance_score:.1f}", f"{a.risk_score:.1f}",
            a.status.value, a.last_scanned.isoformat() if a.last_scanned else "",
        ])
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=compliance_report.csv"},
    )


@router.get("/patch-status")
async def export_patch_status_report(
    format: str = Query("csv", enum=["csv", "json"]),
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy.orm import selectinload
    records = (await db.execute(
        select(AssetPatch)
        .options(selectinload(AssetPatch.asset), selectinload(AssetPatch.patch))
    )).scalars().all()

    if format == "json":
        import json
        data = [
            {
                "asset": r.asset.hostname,
                "patch": r.patch.patch_uid,
                "title": r.patch.title,
                "severity": r.patch.severity.value,
                "status": r.status.value,
                "detected_at": r.detected_at.isoformat(),
                "installed_at": r.installed_at.isoformat() if r.installed_at else None,
            }
            for r in records
        ]
        return StreamingResponse(
            io.BytesIO(json.dumps(data, indent=2).encode()),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=patch_status_report.json"},
        )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Asset", "Patch UID", "Title", "Severity", "Status", "Detected At", "Installed At"])
    for r in records:
        writer.writerow([
            r.asset.hostname, r.patch.patch_uid, r.patch.title,
            r.patch.severity.value, r.status.value,
            r.detected_at.isoformat(),
            r.installed_at.isoformat() if r.installed_at else "",
        ])
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=patch_status_report.csv"},
    )


@router.get("/vulnerability-exposure")
async def export_vulnerability_report(
    format: str = Query("csv", enum=["csv", "json"]),
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy.orm import selectinload
    records = (await db.execute(
        select(AssetVulnerability)
        .options(selectinload(AssetVulnerability.asset), selectinload(AssetVulnerability.vulnerability))
        .where(AssetVulnerability.status == VulnStatus.OPEN)
    )).scalars().all()

    if format == "json":
        import json
        data = [
            {
                "asset": r.asset.hostname,
                "cve_id": r.vulnerability.cve_id,
                "severity": r.vulnerability.severity.value,
                "cvss_score": r.vulnerability.cvss_v3_score,
                "exploit_available": r.vulnerability.exploit_available,
                "detected_at": r.detected_at.isoformat(),
            }
            for r in records
        ]
        return StreamingResponse(
            io.BytesIO(json.dumps(data, indent=2).encode()),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=vulnerability_report.json"},
        )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Asset", "CVE ID", "Severity", "CVSS Score", "Exploit Available", "Detected At"])
    for r in records:
        writer.writerow([
            r.asset.hostname, r.vulnerability.cve_id, r.vulnerability.severity.value,
            r.vulnerability.cvss_v3_score or "", r.vulnerability.exploit_available,
            r.detected_at.isoformat(),
        ])
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=vulnerability_report.csv"},
    )
