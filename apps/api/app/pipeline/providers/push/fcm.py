import firebase_admin
from firebase_admin import credentials, messaging
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)

_app = None


def _get_firebase_app():
    global _app
    if _app is not None:
        return _app

    if not settings.firebase_credentials:
        logger.warning("firebase_not_configured")
        return None

    try:
        cred = credentials.Certificate(settings.firebase_credentials)
        _app = firebase_admin.initialize_app(cred)
        return _app
    except Exception as e:
        logger.error("firebase_init_failed", error=str(e))
        return None


async def send_push_notification(worker_id: str, title: str, body: str, data: dict | None = None):
    app = _get_firebase_app()
    if not app:
        return

    from app.db.models.worker import DeviceToken
    from sqlalchemy.ext.asyncio import AsyncSession
    from app.db.session import async_session_maker

    async with async_session_maker() as db:
        from sqlalchemy import select
        result = await db.execute(select(DeviceToken).where(DeviceToken.worker_id == worker_id))
        tokens = [t.token for t in result.scalars().all()]

    if not tokens:
        logger.warning("no_device_tokens", worker_id=worker_id)
        return

    for token in tokens:
        try:
            message = messaging.Message(
                notification=messaging.Notification(title=title, body=body),
                data=data or {},
                token=token,
            )
            response = messaging.send(message, app=app)
            logger.info("fcm_sent", worker_id=worker_id, response=response)
        except Exception as e:
            logger.error("fcm_failed", worker_id=worker_id, token=token[:10], error=str(e))


async def send_alert_notification(db, alert):
    """Send push notification for an alert. Called from visit_service."""
    from app.db.models.worker import DeviceToken
    from app.db.models.beneficiary import Beneficiary
    from sqlalchemy import select

    # Get the worker_id from the alert's visit/beneficiary
    from app.db.models.visit import Visit
    visit = await db.execute(select(Visit).where(Visit.id == alert.visit_id))
    visit = visit.scalar_one_or_none()
    if not visit:
        return

    worker_id = visit.worker_id

    # Create notification content based on alert severity
    severity_labels = {
        "info": "Information",
        "warning": "Warning",
        "critical": "Critical Alert"
    }
    title = f"SevaVani: {severity_labels.get(alert.severity.value, 'Alert')}"
    body = alert.message_key  # This should be translated on the client

    await send_push_notification(
        worker_id=str(worker_id),
        title=title,
        body=body,
        data={
            "alert_id": str(alert.id),
            "severity": alert.severity.value,
            "type": "alert"
        }
    )