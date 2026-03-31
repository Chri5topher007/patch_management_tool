from app.workers.celery_app import celery_app
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)


@celery_app.task
def notify_deployment_complete_task(deployment_id: str, success: int, failed: int):
    """Send notifications when a deployment completes."""
    logger.info(f"Notifying deployment complete: {deployment_id}")
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        from app.config import settings
        from app.models.deployment import Deployment
        from app.models.notification import Notification, NotificationType
        from app.models.user import User

        engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
        with Session(engine) as db:
            deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
            if not deployment or not deployment.notify_on_complete:
                return

            # Notify all admin users
            admins = db.query(User).join(User.role).filter(
                User.is_active == True
            ).all()

            status = "completed successfully" if failed == 0 else f"completed with {failed} failures"
            for user in admins:
                notif = Notification(
                    user_id=user.id,
                    type=NotificationType.DEPLOYMENT_COMPLETED if failed == 0 else NotificationType.DEPLOYMENT_FAILED,
                    title=f"Deployment {deployment.name} {status}",
                    message=f"Deployment '{deployment.name}' finished: {success} succeeded, {failed} failed.",
                    metadata={"deployment_id": deployment_id, "success": success, "failed": failed},
                )
                db.add(notif)
            db.commit()

            # Send email if configured
            if deployment.notification_emails:
                send_email_task.delay(
                    to=deployment.notification_emails,
                    subject=f"[PatchMgr] Deployment {deployment.name} {status}",
                    body=f"Deployment '{deployment.name}' has finished.\n"
                         f"Success: {success}\nFailed: {failed}",
                )

            # Send Slack notification
            if settings.SLACK_WEBHOOK_URL:
                send_slack_task.delay(
                    message=f":white_check_mark: Deployment *{deployment.name}* {status}. "
                            f"Success: {success}, Failed: {failed}"
                )

    except Exception as e:
        logger.error(f"Notification task error: {e}")


@celery_app.task
def send_email_task(to: list, subject: str, body: str):
    """Send email notifications."""
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        from app.config import settings

        if not settings.SMTP_USER:
            logger.info("SMTP not configured, skipping email")
            return

        msg = MIMEMultipart()
        msg["From"] = settings.EMAIL_FROM
        msg["To"] = ", ".join(to)
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.EMAIL_FROM, to, msg.as_string())

        logger.info(f"Email sent to {to}")
    except Exception as e:
        logger.error(f"Email send failed: {e}")


@celery_app.task
def send_slack_task(message: str):
    """Send Slack notification via webhook."""
    try:
        import httpx
        from app.config import settings

        if not settings.SLACK_WEBHOOK_URL:
            return

        httpx.post(settings.SLACK_WEBHOOK_URL, json={"text": message}, timeout=10)
        logger.info("Slack notification sent")
    except Exception as e:
        logger.error(f"Slack notification failed: {e}")
