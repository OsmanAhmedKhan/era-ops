import logging
from app.core.extensions import db
from app.models.notification import Notification
from app.models.user import UserProfile
from app.notifications.email_adapter import get_email_adapter

logger = logging.getLogger(__name__)


def create_notification(
    recipient_id: str,
    notification_type: str,
    message: str,
    incident_id: str | None = None,
    actor_id: str | None = None,
) -> Notification | None:
    """Persist an in-app notification (skips notifying the actor about their own action)."""
    if not recipient_id or recipient_id == actor_id:
        return None

    notif = Notification(
        recipient_id=recipient_id,
        incident_id=incident_id,
        notification_type=notification_type,
        message=message[:500],
        is_read=False,
    )
    db.session.add(notif)

    # Non-blocking optional email dispatch
    try:
        recipient = db.session.get(UserProfile, recipient_id)
        if recipient:
            get_email_adapter().send(
                to_email=recipient.email,
                subject=f"[ERA Ops] {notification_type.replace('_', ' ').title()}",
                body=message,
            )
    except Exception as exc:
        logger.warning("Optional email notification failed: %s", exc)

    return notif