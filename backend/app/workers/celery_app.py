from celery import Celery
from app.config import settings

celery_app = Celery(
    "patch_management",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.workers.patch_tasks",
        "app.workers.scan_tasks",
        "app.workers.notification_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    # Beat schedule for recurring tasks
    beat_schedule={
        "sync-patches-daily": {
            "task": "app.workers.patch_tasks.sync_patches_task",
            "schedule": 86400.0,  # every 24 hours
        },
        "scan-all-assets-every-6h": {
            "task": "app.workers.scan_tasks.scan_all_assets_task",
            "schedule": 21600.0,  # every 6 hours
        },
        "check-compliance-hourly": {
            "task": "app.workers.scan_tasks.compute_compliance_task",
            "schedule": 3600.0,  # every hour
        },
        "process-scheduled-deployments": {
            "task": "app.workers.patch_tasks.process_scheduled_deployments_task",
            "schedule": 300.0,  # every 5 minutes
        },
    },
)
