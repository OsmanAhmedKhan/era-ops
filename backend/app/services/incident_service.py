from datetime import datetime, timezone
from app.core.extensions import db
from app.models.audit import AuditEvent
from app.models.incident import (
    Category,
    Incident,
    IncidentStatus,
    PriorityLevel,
    SeverityLevel,
)
from app.models.user import UserProfile, UserRole
from app.services.notification_service import create_notification

DEFAULT_CATEGORIES = [
    ("Application", "Application bugs, crashes, and functional defects"),
    ("Infrastructure", "Servers, containers, and cloud compute issues"),
    ("Network", "DNS, routing, VPN, and connectivity problems"),
    ("Database", "Database outages, replication lag, and query failures"),
    ("Security", "Security vulnerabilities, unauthorized access, and alerts"),
    ("Deployment", "CI/CD pipeline and release deployment failures"),
    ("Performance", "Latency spikes, high CPU/memory, and degradation"),
    ("Other", "General operational incidents"),
]

ALLOWED_STATUS_TRANSITIONS = {
    IncidentStatus.OPEN: {IncidentStatus.ACKNOWLEDGED, IncidentStatus.IN_PROGRESS},
    IncidentStatus.ACKNOWLEDGED: {IncidentStatus.IN_PROGRESS},
    IncidentStatus.IN_PROGRESS: {IncidentStatus.RESOLVED},
    IncidentStatus.RESOLVED: {IncidentStatus.CLOSED},
    IncidentStatus.CLOSED: set(),
}


class ServiceError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def seed_default_categories() -> list[Category]:
    created = []
    for name, desc in DEFAULT_CATEGORIES:
        if not Category.query.filter_by(name=name).first():
            cat = Category(name=name, description=desc, is_active=True)
            db.session.add(cat)
            created.append(cat)
    if created:
        db.session.commit()
    return created


def _next_incident_number() -> str:
    last = Incident.query.order_by(Incident.incident_number.desc()).first()
    if not last:
        return "INC-0001"
    try:
        num = int(last.incident_number.split("-")[1]) + 1
    except (IndexError, ValueError):
        num = Incident.query.count() + 1
    return f"INC-{num:04d}"


def _check_version(incident: Incident, expected_version: int) -> None:
    if incident.version != expected_version:
        raise ServiceError(
            "CONFLICT",
            "Incident was modified by another request. Refresh and retry.",
            409,
        )


def can_view_incident(user: UserProfile, incident: Incident) -> bool:
    if user.role in (UserRole.ADMIN, UserRole.RESPONDER):
        return True
    return incident.reporter_id == user.id


def get_authorized_incident(user: UserProfile, incident_id: str) -> Incident:
    incident = db.session.get(Incident, incident_id)
    if not incident:
        raise ServiceError("NOT_FOUND", "Incident not found.", 404)
    if not can_view_incident(user, incident):
        raise ServiceError(
            "FORBIDDEN", "You do not have permission to access this incident.", 403
        )
    return incident


def create_incident(user: UserProfile, data: dict) -> Incident:
    category = db.session.get(Category, data["category_id"])
    if not category or not category.is_active:
        raise ServiceError("VALIDATION_ERROR", "Invalid or inactive category.", 422)

    incident = Incident(
        incident_number=_next_incident_number(),
        title=data["title"].strip(),
        description=data["description"].strip(),
        category_id=category.id,
        severity=SeverityLevel(data["severity"]),
        priority=PriorityLevel(data["priority"]),
        status=IncidentStatus.OPEN,
        reporter_id=user.id,
        due_date=data.get("due_date"),
    )
    db.session.add(incident)
    db.session.flush()

    db.session.add(
        AuditEvent(
            actor_id=user.id,
            action="INCIDENT_CREATED",
            entity_type="INCIDENT",
            entity_id=incident.id,
            new_state={
                "incident_number": incident.incident_number,
                "status": incident.status.value,
                "severity": incident.severity.value,
                "priority": incident.priority.value,
            },
        )
    )
    db.session.commit()
    return incident


def update_incident(user: UserProfile, incident_id: str, data: dict) -> Incident:
    incident = get_authorized_incident(user, incident_id)
    _check_version(incident, data["version"])

    if user.role == UserRole.REPORTER:
        if incident.reporter_id != user.id or incident.status != IncidentStatus.OPEN:
            raise ServiceError(
                "FORBIDDEN",
                "Reporters can only edit their own OPEN incidents.",
                403,
            )
        allowed_fields = {"title", "description"}
        if any(k not in allowed_fields and k != "version" for k in data):
            raise ServiceError(
                "FORBIDDEN",
                "Reporters can only update title and description.",
                403,
            )
    elif user.role == UserRole.RESPONDER:
        if incident.assignee_id != user.id:
            raise ServiceError(
                "FORBIDDEN",
                "Responders can only edit incidents assigned to them.",
                403,
            )

    prev = {}
    new = {}

    for field in ("title", "description"):
        if field in data:
            val = data[field].strip()
            if getattr(incident, field) != val:
                prev[field] = getattr(incident, field)
                setattr(incident, field, val)
                new[field] = val

    if "category_id" in data:
        cat = db.session.get(Category, data["category_id"])
        if not cat or not cat.is_active:
            raise ServiceError("VALIDATION_ERROR", "Invalid category.", 422)
        if incident.category_id != cat.id:
            prev["category_id"] = incident.category_id
            incident.category_id = cat.id
            new["category_id"] = cat.id

    if "severity" in data:
        sev = SeverityLevel(data["severity"])
        if incident.severity != sev:
            prev["severity"] = incident.severity.value
            incident.severity = sev
            new["severity"] = sev.value

    if "priority" in data:
        prio = PriorityLevel(data["priority"])
        if incident.priority != prio:
            prev["priority"] = incident.priority.value
            incident.priority = prio
            new["priority"] = prio.value

    if "due_date" in data:
        prev["due_date"] = incident.due_date.isoformat() if incident.due_date else None
        incident.due_date = data["due_date"]
        new["due_date"] = incident.due_date.isoformat() if incident.due_date else None

    if new:
        incident.version += 1
        db.session.add(
            AuditEvent(
                actor_id=user.id,
                action="INCIDENT_UPDATED",
                entity_type="INCIDENT",
                entity_id=incident.id,
                previous_state=prev,
                new_state=new,
            )
        )
        db.session.commit()

    return incident


def assign_incident(
    admin: UserProfile, incident_id: str, assignee_id: str | None, version: int
) -> Incident:
    incident = db.session.get(Incident, incident_id)
    if not incident:
        raise ServiceError("NOT_FOUND", "Incident not found.", 404)
    _check_version(incident, version)

    if assignee_id is not None:
        target = db.session.get(UserProfile, assignee_id)
        if not target or not target.is_active:
            raise ServiceError("VALIDATION_ERROR", "Assignee not found or inactive.", 422)
        if target.role not in (UserRole.ADMIN, UserRole.RESPONDER):
            raise ServiceError(
                "VALIDATION_ERROR",
                "Incidents can only be assigned to a Responder or Administrator.",
                422,
            )

    prev_assignee = incident.assignee_id
    incident.assignee_id = assignee_id
    incident.version += 1

    action = "INCIDENT_REASSIGNED" if prev_assignee and assignee_id else "INCIDENT_ASSIGNED"
    db.session.add(
        AuditEvent(
            actor_id=admin.id,
            action=action,
            entity_type="INCIDENT",
            entity_id=incident.id,
            previous_state={"assignee_id": prev_assignee},
            new_state={"assignee_id": assignee_id},
        )
    )
    if assignee_id:
        create_notification(
            recipient_id=assignee_id,
            notification_type=action,
            message=f"You were assigned to {incident.incident_number}: {incident.title}",
            incident_id=incident.id,
            actor_id=admin.id,
        )
    db.session.commit()
    return incident


def transition_status(
    user: UserProfile, incident_id: str, target_status_str: str, version: int
) -> Incident:
    incident = get_authorized_incident(user, incident_id)
    _check_version(incident, version)

    target_status = IncidentStatus(target_status_str)

    if user.role == UserRole.REPORTER:
        raise ServiceError("FORBIDDEN", "Reporters cannot change incident status.", 403)

    if user.role == UserRole.RESPONDER:
        if incident.assignee_id != user.id:
            raise ServiceError(
                "FORBIDDEN", "Responders can only update status on assigned incidents.", 403
            )
        if target_status == IncidentStatus.CLOSED:
            raise ServiceError("FORBIDDEN", "Only administrators can close incidents.", 403)

    if target_status not in ALLOWED_STATUS_TRANSITIONS.get(incident.status, set()):
        raise ServiceError(
            "INVALID_TRANSITION",
            f"Cannot transition incident from {incident.status.value} to {target_status.value}.",
            409,
        )

    prev_status = incident.status.value
    incident.status = target_status
    incident.version += 1
    if target_status == IncidentStatus.CLOSED:
        incident.closed_at = datetime.now(timezone.utc)

    db.session.add(
        AuditEvent(
            actor_id=user.id,
            action="STATUS_CHANGED",
            entity_type="INCIDENT",
            entity_id=incident.id,
            previous_state={"status": prev_status},
            new_state={"status": target_status.value},
        )
    )
    create_notification(
        recipient_id=incident.reporter_id,
        notification_type="STATUS_CHANGED",
        message=f"{incident.incident_number} status changed to {target_status.value}.",
        incident_id=incident.id,
        actor_id=user.id,
    )
    db.session.commit()
    return incident


def resolve_incident(
    user: UserProfile, incident_id: str, resolution_summary: str, version: int
) -> Incident:
    incident = get_authorized_incident(user, incident_id)
    _check_version(incident, version)

    if user.role == UserRole.REPORTER:
        raise ServiceError("FORBIDDEN", "Reporters cannot resolve incidents.", 403)
    if user.role == UserRole.RESPONDER and incident.assignee_id != user.id:
        raise ServiceError(
            "FORBIDDEN", "Responders can only resolve incidents assigned to them.", 403
        )
    if incident.status != IncidentStatus.IN_PROGRESS:
        raise ServiceError(
            "INVALID_TRANSITION",
            f"Only IN_PROGRESS incidents can be resolved (current: {incident.status.value}).",
            409,
        )

    prev_status = incident.status.value
    incident.status = IncidentStatus.RESOLVED
    incident.resolution_summary = resolution_summary.strip()
    incident.resolved_at = datetime.now(timezone.utc)
    incident.version += 1

    db.session.add(
        AuditEvent(
            actor_id=user.id,
            action="INCIDENT_RESOLVED",
            entity_type="INCIDENT",
            entity_id=incident.id,
            previous_state={"status": prev_status},
            new_state={
                "status": IncidentStatus.RESOLVED.value,
                "resolution_summary": incident.resolution_summary,
            },
        )
    )
    create_notification(
        recipient_id=incident.reporter_id,
        notification_type="INCIDENT_RESOLVED",
        message=f"{incident.incident_number} has been resolved.",
        incident_id=incident.id,
        actor_id=user.id,
    )
    db.session.commit()
    return incident


def reopen_incident(
    user: UserProfile, incident_id: str, reason: str, version: int
) -> Incident:
    incident = get_authorized_incident(user, incident_id)
    _check_version(incident, version)

    if user.role == UserRole.REPORTER:
        raise ServiceError("FORBIDDEN", "Reporters cannot reopen incidents.", 403)
    if user.role == UserRole.RESPONDER:
        if incident.assignee_id != user.id or incident.status != IncidentStatus.RESOLVED:
            raise ServiceError(
                "FORBIDDEN",
                "Responders can only reopen their own RESOLVED incidents.",
                403,
            )
    if incident.status not in (IncidentStatus.RESOLVED, IncidentStatus.CLOSED):
        raise ServiceError(
            "INVALID_TRANSITION",
            "Only RESOLVED or CLOSED incidents can be reopened.",
            409,
        )

    prev_status = incident.status.value
    incident.status = IncidentStatus.OPEN
    incident.resolved_at = None
    incident.closed_at = None
    incident.version += 1

    db.session.add(
        AuditEvent(
            actor_id=user.id,
            action="INCIDENT_REOPENED",
            entity_type="INCIDENT",
            entity_id=incident.id,
            previous_state={"status": prev_status},
            new_state={"status": IncidentStatus.OPEN.value},
            event_metadata={"reason": reason.strip()},
        )
    )
    for uid in {incident.reporter_id, incident.assignee_id}:
        if uid:
            create_notification(
                recipient_id=uid,
                notification_type="INCIDENT_REOPENED",
                message=f"{incident.incident_number} was reopened.",
                incident_id=incident.id,
                actor_id=user.id,
            )
    db.session.commit()
    return incident