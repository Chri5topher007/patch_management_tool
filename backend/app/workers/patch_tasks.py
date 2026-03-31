from app.workers.celery_app import celery_app
from celery.utils.log import get_task_logger
from datetime import datetime
import httpx

logger = get_task_logger(__name__)


@celery_app.task(bind=True, max_retries=3)
def sync_patches_task(self):
    """Fetch latest patch metadata from vendor sources."""
    logger.info("Starting patch sync task")
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        from app.config import settings
        from app.models.patch import Patch, PatchCVE, PatchSeverity, PatchCategory

        engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
        with Session(engine) as db:
            # Microsoft Security Update Guide (MSRC API)
            _sync_microsoft_patches(db)
            db.commit()
        logger.info("Patch sync completed")
        return {"status": "success"}
    except Exception as exc:
        logger.error(f"Patch sync failed: {exc}")
        raise self.retry(exc=exc, countdown=60)


def _sync_microsoft_patches(db):
    """Fetch Microsoft patches from MSRC API (simplified)."""
    try:
        # In production, use: https://api.msrc.microsoft.com/cvrf/v3.0/updates
        logger.info("Syncing Microsoft patches")
        # Placeholder - real implementation would parse CVRF/OVAL feeds
    except Exception as e:
        logger.error(f"Microsoft patch sync error: {e}")


@celery_app.task(bind=True, max_retries=3)
def execute_deployment_task(self, deployment_id: str):
    """Execute a patch deployment against target assets."""
    logger.info(f"Executing deployment {deployment_id}")
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session, selectinload
        from app.config import settings
        from app.models.deployment import Deployment, DeploymentResult, DeploymentStatus, AssetDeploymentStatus
        from app.models.asset import Asset

        engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
        with Session(engine) as db:
            deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
            if not deployment:
                logger.error(f"Deployment {deployment_id} not found")
                return

            deployment.status = DeploymentStatus.IN_PROGRESS
            deployment.started_at = datetime.utcnow()
            db.commit()

            success = 0
            failed = 0

            for da in deployment.deployment_assets:
                result = DeploymentResult(
                    deployment_id=deployment.id,
                    asset_id=da.asset_id,
                    patch_id=da.patch_id,
                    started_at=datetime.utcnow(),
                )
                try:
                    asset = db.query(Asset).filter(Asset.id == da.asset_id).first()
                    patch = da.patch

                    # Dispatch to appropriate executor
                    if asset.agent_installed:
                        _deploy_via_agent(asset, patch, result)
                    else:
                        _deploy_agentless(asset, patch, result)

                    result.status = AssetDeploymentStatus.SUCCESS
                    da.status = AssetDeploymentStatus.SUCCESS
                    success += 1
                except Exception as e:
                    result.status = AssetDeploymentStatus.FAILED
                    result.error_message = str(e)
                    da.status = AssetDeploymentStatus.FAILED
                    failed += 1
                    logger.error(f"Failed to deploy patch on asset {da.asset_id}: {e}")
                finally:
                    result.completed_at = datetime.utcnow()
                    db.add(result)

            # Update deployment stats
            deployment.success_count = success
            deployment.failed_count = failed
            deployment.pending_count = 0
            deployment.completed_at = datetime.utcnow()

            # Check rollback threshold
            total = success + failed
            if total > 0 and failed / total * 100 > deployment.rollback_threshold_percent:
                if deployment.rollback_on_failure:
                    deployment.status = DeploymentStatus.ROLLED_BACK
                    logger.warning(f"Deployment {deployment_id} rolled back due to high failure rate")
                else:
                    deployment.status = DeploymentStatus.PARTIALLY_COMPLETED
            elif failed == 0:
                deployment.status = DeploymentStatus.COMPLETED
            else:
                deployment.status = DeploymentStatus.PARTIALLY_COMPLETED

            db.commit()
            logger.info(f"Deployment {deployment_id} finished: {success} success, {failed} failed")

            # Send notifications
            from app.workers.notification_tasks import notify_deployment_complete_task
            notify_deployment_complete_task.delay(deployment_id, success, failed)

            return {"deployment_id": deployment_id, "success": success, "failed": failed}
    except Exception as exc:
        logger.error(f"Deployment task error: {exc}")
        raise self.retry(exc=exc, countdown=30)


def _deploy_via_agent(asset, patch, result):
    """Deploy patch using the installed agent (gRPC/HTTP to agent)."""
    logger.info(f"Deploying {patch.patch_uid} on {asset.hostname} via agent")
    # In production: call the lightweight agent API on the endpoint
    result.output = f"Patch {patch.patch_uid} deployed via agent on {asset.hostname}"


def _deploy_agentless(asset, patch, result):
    """Deploy patch using WinRM (Windows) or SSH (Linux/macOS)."""
    logger.info(f"Deploying {patch.patch_uid} on {asset.hostname} via agentless")
    if asset.os_type.value == "windows":
        _deploy_winrm(asset, patch, result)
    else:
        _deploy_ssh(asset, patch, result)


def _deploy_winrm(asset, patch, result):
    """Deploy via WinRM (Windows Remote Management)."""
    # In production: use pywinrm library
    result.output = f"WinRM deployment of {patch.patch_uid} on {asset.hostname}"


def _deploy_ssh(asset, patch, result):
    """Deploy via SSH (Linux/macOS)."""
    # In production: use paramiko or asyncssh
    result.output = f"SSH deployment of {patch.patch_uid} on {asset.hostname}"


@celery_app.task
def process_scheduled_deployments_task():
    """Check for deployments that are scheduled and ready to run."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.deployment import Deployment, DeploymentStatus

    engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
    with Session(engine) as db:
        due_deployments = db.query(Deployment).filter(
            Deployment.status == DeploymentStatus.SCHEDULED,
            Deployment.scheduled_at <= datetime.utcnow(),
        ).all()

        for deployment in due_deployments:
            logger.info(f"Triggering scheduled deployment: {deployment.id}")
            execute_deployment_task.delay(str(deployment.id))

    return {"triggered": len(due_deployments)}
