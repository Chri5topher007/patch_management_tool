from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from app.database import get_db
from app.models.user import User
from app.models.asset import Asset, AssetStatus
from app.models.patch import Patch, AssetPatch, PatchSeverity
from app.models.vulnerability import Vulnerability, AssetVulnerability, VulnSeverity, VulnStatus
from app.models.deployment import Deployment, DeploymentStatus
from app.models.audit import AuditLog
from app.schemas.dashboard import DashboardSummary, ComplianceTrendPoint, RecentActivity
from app.core.deps import get_current_active_user

router = APIRouter()


@router.get("", response_model=DashboardSummary)
async def get_dashboard(
    _: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = now - timedelta(days=7)
    month_start = now - timedelta(days=30)

    # Assets
    total_assets = (await db.execute(select(func.count(Asset.id)))).scalar() or 0
    online_assets = (await db.execute(select(func.count(Asset.id)).where(Asset.status == AssetStatus.ONLINE))).scalar() or 0
    offline_assets = (await db.execute(select(func.count(Asset.id)).where(Asset.status == AssetStatus.OFFLINE))).scalar() or 0

    # Patches
    total_patches = (await db.execute(select(func.count(Patch.id)).where(Patch.is_active == True))).scalar() or 0
    critical_missing = (await db.execute(
        select(func.count(AssetPatch.id)).where(
            AssetPatch.status == "missing",
            AssetPatch.patch_id.in_(select(Patch.id).where(Patch.severity == PatchSeverity.CRITICAL))
        )
    )).scalar() or 0
    patches_today = (await db.execute(
        select(func.count(AssetPatch.id)).where(AssetPatch.installed_at >= today_start)
    )).scalar() or 0
    patches_week = (await db.execute(
        select(func.count(AssetPatch.id)).where(AssetPatch.installed_at >= week_start)
    )).scalar() or 0

    # Vulnerabilities
    total_vulns = (await db.execute(select(func.count(Vulnerability.id)))).scalar() or 0
    critical_vulns = (await db.execute(
        select(func.count(Vulnerability.id)).where(Vulnerability.severity == VulnSeverity.CRITICAL)
    )).scalar() or 0
    high_vulns = (await db.execute(
        select(func.count(Vulnerability.id)).where(Vulnerability.severity == VulnSeverity.HIGH)
    )).scalar() or 0
    open_vulns = (await db.execute(
        select(func.count(AssetVulnerability.id)).where(AssetVulnerability.status == VulnStatus.OPEN)
    )).scalar() or 0

    # Deployments
    active_deployments = (await db.execute(
        select(func.count(Deployment.id)).where(Deployment.status == DeploymentStatus.IN_PROGRESS)
    )).scalar() or 0
    pending_approvals = (await db.execute(
        select(func.count(Deployment.id)).where(Deployment.status == DeploymentStatus.PENDING_APPROVAL)
    )).scalar() or 0
    month_deployments = (await db.execute(
        select(func.count(Deployment.id)).where(Deployment.created_at >= month_start)
    )).scalar() or 0

    # Deployment success rate
    completed = (await db.execute(
        select(func.count(Deployment.id)).where(Deployment.status == DeploymentStatus.COMPLETED)
    )).scalar() or 0
    failed = (await db.execute(
        select(func.count(Deployment.id)).where(Deployment.status == DeploymentStatus.FAILED)
    )).scalar() or 0
    success_rate = (completed / (completed + failed) * 100) if (completed + failed) > 0 else 0.0

    # Compliance
    avg_compliance = (await db.execute(select(func.avg(Asset.compliance_score)))).scalar() or 0.0
    below_threshold = (await db.execute(
        select(func.count(Asset.id)).where(Asset.compliance_score < 70)
    )).scalar() or 0

    # Compliance trend (last 7 days)
    compliance_trend = []
    for i in range(6, -1, -1):
        day = now - timedelta(days=i)
        compliance_trend.append(ComplianceTrendPoint(
            date=day.strftime("%Y-%m-%d"),
            score=round(avg_compliance, 1),  # in production, store historical snapshots
        ))

    # Recent activity
    recent_logs = (await db.execute(
        select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(10)
    )).scalars().all()
    recent_activity = [
        RecentActivity(
            action=log.action,
            resource_type=log.resource_type,
            resource_name=log.resource_name,
            user=None,
            timestamp=log.timestamp,
        )
        for log in recent_logs
    ]

    # Top vulnerable assets
    top_vuln_assets_q = (await db.execute(
        select(Asset.id, Asset.hostname, func.count(AssetVulnerability.id).label("vuln_count"))
        .join(AssetVulnerability, AssetVulnerability.asset_id == Asset.id)
        .where(AssetVulnerability.status == VulnStatus.OPEN)
        .group_by(Asset.id, Asset.hostname)
        .order_by(func.count(AssetVulnerability.id).desc())
        .limit(5)
    )).all()
    top_vulnerable_assets = [{"id": str(r[0]), "hostname": r[1], "vuln_count": r[2]} for r in top_vuln_assets_q]

    # Top missing patches
    top_patches_q = (await db.execute(
        select(Patch.id, Patch.title, Patch.severity, func.count(AssetPatch.id).label("missing_count"))
        .join(AssetPatch, AssetPatch.patch_id == Patch.id)
        .where(AssetPatch.status == "missing")
        .group_by(Patch.id, Patch.title, Patch.severity)
        .order_by(func.count(AssetPatch.id).desc())
        .limit(5)
    )).all()
    top_missing_patches = [
        {"id": str(r[0]), "title": r[1], "severity": r[2].value, "missing_count": r[3]}
        for r in top_patches_q
    ]

    return DashboardSummary(
        total_assets=total_assets,
        online_assets=online_assets,
        offline_assets=offline_assets,
        total_patches=total_patches,
        critical_missing=critical_missing,
        patches_deployed_today=patches_today,
        patches_deployed_week=patches_week,
        total_vulnerabilities=total_vulns,
        critical_vulns=critical_vulns,
        high_vulns=high_vulns,
        open_vulns=open_vulns,
        active_deployments=active_deployments,
        pending_approvals=pending_approvals,
        deployments_this_month=month_deployments,
        deployment_success_rate=round(success_rate, 1),
        avg_compliance_score=round(avg_compliance, 1),
        assets_below_threshold=below_threshold,
        compliance_trend=compliance_trend,
        recent_activity=recent_activity,
        top_vulnerable_assets=top_vulnerable_assets,
        top_missing_patches=top_missing_patches,
    )
