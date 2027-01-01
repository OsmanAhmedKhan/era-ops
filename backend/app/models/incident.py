from datetime import datetime, timezone
import enum
import uuid
from app.core.extensions import db


class SeverityLevel(str, enum.Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class PriorityLevel(str, enum.Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class IncidentStatus(str, enum.Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(64), unique=True, nullable=False, index=True)
    description = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "is_active": self.is_active,
        }


class Incident(db.Model):
    __tablename__ = "incidents"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    incident_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category_id = db.Column(
        db.String(36), db.ForeignKey("categories.id"), nullable=False, index=True
    )
    severity = db.Column(
        db.Enum(SeverityLevel, native_enum=False), nullable=False, index=True
    )
    priority = db.Column(
        db.Enum(PriorityLevel, native_enum=False), nullable=False, index=True
    )
    status = db.Column(
        db.Enum(IncidentStatus, native_enum=False),
        nullable=False,
        default=IncidentStatus.OPEN,
        index=True,
    )
    reporter_id = db.Column(
        db.String(36), db.ForeignKey("user_profiles.id"), nullable=False, index=True
    )
    assignee_id = db.Column(
        db.String(36), db.ForeignKey("user_profiles.id"), nullable=True, index=True
    )
    due_date = db.Column(db.DateTime(timezone=True), nullable=True)
    resolved_at = db.Column(db.DateTime(timezone=True), nullable=True)
    closed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    resolution_summary = db.Column(db.Text, nullable=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    category = db.relationship("Category", lazy="joined")
    reporter = db.relationship(
        "UserProfile", foreign_keys=[reporter_id], lazy="joined"
    )
    assignee = db.relationship(
        "UserProfile", foreign_keys=[assignee_id], lazy="joined"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "incident_number": self.incident_number,
            "title": self.title,
            "description": self.description,
            "category": self.category.to_dict() if self.category else None,
            "severity": self.severity.value,
            "priority": self.priority.value,
            "status": self.status.value,
            "reporter": (
                {
                    "id": self.reporter.id,
                    "display_name": self.reporter.display_name,
                    "email": self.reporter.email,
                }
                if self.reporter
                else None
            ),
            "assignee": (
                {
                    "id": self.assignee.id,
                    "display_name": self.assignee.display_name,
                    "email": self.assignee.email,
                }
                if self.assignee
                else None
            ),
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
            "resolution_summary": self.resolution_summary,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }