from datetime import datetime, timezone
import uuid
from app.core.extensions import db


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    incident_id = db.Column(
        db.String(36), db.ForeignKey("incidents.id"), nullable=False, index=True
    )
    author_id = db.Column(
        db.String(36), db.ForeignKey("user_profiles.id"), nullable=False, index=True
    )
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    author = db.relationship("UserProfile", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "incident_id": self.incident_id,
            "author": (
                {
                    "id": self.author.id,
                    "display_name": self.author.display_name,
                    "role": self.author.role.value,
                }
                if self.author
                else None
            ),
            "content": self.content,
            "created_at": self.created_at.isoformat(),
        }