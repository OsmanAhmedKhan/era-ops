from datetime import datetime, timezone
import uuid
from app.core.extensions import db


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    recipient_id = db.Column(
        db.String(36), db.ForeignKey("user_profiles.id"), nullable=False, index=True
    )
    incident_id = db.Column(
        db.String(36), db.ForeignKey("incidents.id"), nullable=True, index=True
    )
    notification_type = db.Column(db.String(64), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "recipient_id": self.recipient_id,
            "incident_id": self.incident_id,
            "notification_type": self.notification_type,
            "message": self.message,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat(),
        }