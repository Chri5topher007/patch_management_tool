from app.workers.celery_app import celery_app
from celery.utils.log import get_task_logger
from datetime import datetime
import httpx

logger = get_task_logger(__name__)


@celery_app.task(bind=True, max_retries=3)
def scan_asset_task(self, asset_id: str):
    """Scan a single asset for missing patches and vulnerabilities."""
    logger.info(f"Scanning asset {asset_id}")
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        from app.config import settings
        from app.models.asset import Asset
        from app.models.patch import Patch, AssetPatch, PatchStatus

        engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
        with Session(engine) as db:
            asset = db.query(Asset).filter(Asset.id == asset_id).first()
            if not asset:
                return {"error": "Asset not found"}

            # In production: invoke agent or WinRM/SSH to get installed patches list
            installed_patch_uids = _get_installed_patches(asset)

            # Find patches applicable to this asset that are missing
            applicable_patches = db.query(Patch).filter(
                Patch.platform == asset.os_type.value,
                Patch.is_active == True,
            ).all()

            for patch in applicable_patches:
                existing = db.query(AssetPatch).filter(
                    AssetPatch.asset_id == asset.id,
                    AssetPatch.patch_id == patch.id,
                ).first()

                if patch.patch_uid in installed_patch_uids:
                    status = PatchStatus.INSTALLED
                else:
                    status = PatchStatus.MISSING

                if existing:
                    existing.status = status
                else:
                    db.add(AssetPatch(asset_id=asset.id, patch_id=patch.id, status=status))

            asset.last_scanned = datetime.utcnow()
            db.commit()

        logger.info(f"Scan complete for asset {asset_id}")
        return {"asset_id": asset_id, "status": "completed"}
    except Exception as exc:
        logger.error(f"Scan failed for {asset_id}: {exc}")
        raise self.retry(exc=exc, countdown=30)


def _get_installed_patches(asset):
    """Return list of installed patch UIDs for an asset."""
    # In production: call agent API or WinRM/SSH
    # Windows: wmic qfe list / Get-HotFix
    # Linux: dpkg -l / rpm -qa
    return []


@celery_app.task
def scan_all_assets_task():
    """Queue scans for all online assets."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.asset import Asset, AssetStatus

    engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
    with Session(engine) as db:
        assets = db.query(Asset).filter(Asset.status == AssetStatus.ONLINE).all()
        for asset in assets:
            scan_asset_task.delay(str(asset.id))
    logger.info(f"Queued scans for {len(assets)} assets")
    return {"queued": len(assets)}


@celery_app.task
def compute_compliance_task():
    """Recalculate compliance scores for all assets."""
    from sqlalchemy import create_engine, func
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.asset import Asset
    from app.models.patch import AssetPatch, PatchStatus, Patch, PatchSeverity
    from app.models.vulnerability import AssetVulnerability, VulnStatus

    engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
    with Session(engine) as db:
        assets = db.query(Asset).all()
        for asset in assets:
            total_patches = db.query(func.count(AssetPatch.id)).filter(
                AssetPatch.asset_id == asset.id
            ).scalar() or 0

            installed_patches = db.query(func.count(AssetPatch.id)).filter(
                AssetPatch.asset_id == asset.id,
                AssetPatch.status == PatchStatus.INSTALLED,
            ).scalar() or 0

            # Compliance = % of patches installed
            if total_patches > 0:
                compliance_score = (installed_patches / total_patches) * 100
            else:
                compliance_score = 100.0

            # Risk score based on open vulnerabilities
            open_critical = db.query(func.count(AssetVulnerability.id)).filter(
                AssetVulnerability.asset_id == asset.id,
                AssetVulnerability.status == VulnStatus.OPEN,
            ).scalar() or 0
            risk_score = min(100.0, open_critical * 10)

            asset.compliance_score = round(compliance_score, 2)
            asset.risk_score = round(risk_score, 2)

        db.commit()
    logger.info(f"Updated compliance scores for {len(assets)} assets")
    return {"updated": len(assets)}


@celery_app.task(bind=True, max_retries=3)
def fetch_cve_task(self, cve_id: str):
    """Fetch CVE details from NVD API."""
    logger.info(f"Fetching CVE data for {cve_id}")
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        from app.config import settings
        from app.models.vulnerability import Vulnerability, VulnSeverity

        headers = {}
        if settings.NVD_API_KEY:
            headers["apiKey"] = settings.NVD_API_KEY

        response = httpx.get(
            f"{settings.NVD_BASE_URL}",
            params={"cveId": cve_id},
            headers=headers,
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()

        if not data.get("vulnerabilities"):
            logger.warning(f"No NVD data found for {cve_id}")
            return

        vuln_data = data["vulnerabilities"][0]["cve"]
        metrics = vuln_data.get("metrics", {})
        cvss_v3 = metrics.get("cvssMetricV31", [{}])[0].get("cvssData", {})
        cvss_score = cvss_v3.get("baseScore")
        cvss_vector = cvss_v3.get("vectorString")

        severity_map = {
            "CRITICAL": VulnSeverity.CRITICAL,
            "HIGH": VulnSeverity.HIGH,
            "MEDIUM": VulnSeverity.MEDIUM,
            "LOW": VulnSeverity.LOW,
        }
        base_severity = cvss_v3.get("baseSeverity", "MEDIUM")
        severity = severity_map.get(base_severity, VulnSeverity.MEDIUM)

        descriptions = vuln_data.get("descriptions", [])
        description = next((d["value"] for d in descriptions if d["lang"] == "en"), None)

        engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
        with Session(engine) as db:
            existing = db.query(Vulnerability).filter(Vulnerability.cve_id == cve_id).first()
            if existing:
                existing.cvss_v3_score = cvss_score
                existing.cvss_v3_vector = cvss_vector
                existing.severity = severity
                existing.description = description
                existing.raw_nvd_data = vuln_data
                existing.modified_date = datetime.utcnow()
            else:
                vuln = Vulnerability(
                    cve_id=cve_id,
                    title=f"{cve_id} - {base_severity}",
                    description=description,
                    severity=severity,
                    cvss_v3_score=cvss_score,
                    cvss_v3_vector=cvss_vector,
                    raw_nvd_data=vuln_data,
                    published_date=datetime.utcnow(),
                )
                db.add(vuln)
            db.commit()

        logger.info(f"CVE {cve_id} data saved")
        return {"cve_id": cve_id, "status": "success"}
    except Exception as exc:
        logger.error(f"CVE fetch failed for {cve_id}: {exc}")
        raise self.retry(exc=exc, countdown=30)
