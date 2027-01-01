from flask import Blueprint, g, jsonify
from sqlalchemy import func
from app.core.extensions import db
from app.models.audit import AuditEvent
from app.models.incident import Category, Incident, IncidentStatus, SeverityLevel
from app.models.user import UserProfile, UserRole
from app.security.auth import require_auth

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/v1/dashboard")


def _scoped_incident_query():
    """Scope dashboard queries based on the authenticated user's role."""
    query = Incident.query
    if g.current_user.role == UserRole.REPORTER:
        return query.filter(Incident.reporter_id == g.current_user.id)
    return query


@dashboard_bp.get("/summary")
@require_auth
def get_summary():
    base = _scoped_incident_query()

    summary = {
        "role": g.current_user.role.value,
        "total_incidents": base.count(),
        "open_incidents": base.filter(Incident.status == IncidentStatus.OPEN).count(),
        "acknowledged_incidents": base.filter(
            Incident.status == IncidentStatus.ACKNOWLEDGED
        ).count(),
        "in_progress_incidents": base.filter(
            Incident.status == IncidentStatus.IN_PROGRESS
        ).count(),
        "resolved_incidents": base.filter(
            Incident.status == IncidentStatus.RESOLVED
        ).count(),
        "closed_incidents": base.filter(
            Incident.status == IncidentStatus.CLOSED
        ).count(),
        "critical_incidents": base.filter(
            Incident.severity == SeverityLevel.CRITICAL
        ).count(),
        "high_incidents": base.filter(
            Incident.severity == SeverityLevel.HIGH
        ).count(),
    }

    if g.current_user.role == UserRole.RESPONDER:
        assigned = Incident.query.filter(Incident.assignee_id == g.current_user.id)
        summary["assigned_to_me"] = assigned.count()
        summary["assigned_in_progress"] = assigned.filter(
            Incident.status == IncidentStatus.IN_PROGRESS
        ).count()
        summary["assigned_requiring_attention"] = assigned.filter(
            Incident.status.in_([IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED])
        ).count()

    return jsonify({"data": summary}), 200


@dashboard_bp.get("/statistics")
@require_auth
def get_statistics():
    is_reporter = g.current_user.role == UserRole.REPORTER

    # Status distribution
    status_q = db.session.query(Incident.status, func.count(Incident.id))
    if is_reporter:
        status_q = status_q.filter(Incident.reporter_id == g.current_user.id)
    by_status = {
        status.value: count
        for status, count in status_q.group_by(Incident.status).all()
    }

    # Severity distribution
    sev_q = db.session.query(Incident.severity, func.count(Incident.id))
    if is_reporter:
        sev_q = sev_q.filter(Incident.reporter_id == g.current_user.id)
    by_severity = {
        sev.value: count
        for sev, count in sev_q.group_by(Incident.severity).all()
    }

    # Category distribution
    cat_q = db.session.query(Category.name, func.count(Incident.id)).join(
        Incident, Incident.category_id == Category.id
    )
    if is_reporter:
        cat_q = cat_q.filter(Incident.reporter_id == g.current_user.id)
    by_category = {
        name: count for name, count in cat_q.group_by(Category.name).all()
    }

    # Responder workload (Admin & Responder only)
    by_assignee = []
    if not is_reporter:
        rows = (
            db.session.query(
                UserProfile.id,
                UserProfile.display_name,
                func.count(Incident.id),
            )
            .join(Incident, Incident.assignee_id == UserProfile.id)
            .group_by(UserProfile.id, UserProfile.display_name)
            .all()
        )
        by_assignee = [
            {"assignee_id": uid, "display_name": name, "count": count}
            for uid, name, count in rows
        ]

    return (
        jsonify(
            {
                "data": {
                    "by_status": by_status,
                    "by_severity": by_severity,
                    "by_category": by_category,
                    "by_assignee": by_assignee,
                }
            }
        ),
        200,
    )


@dashboard_bp.get("/recent-activity")
@require_auth
def get_recent_activity():
    base = _scoped_incident_query()
    recent_incidents = (
        base.order_by(Incident.updated_at.desc()).limit(10).all()
    )

    if g.current_user.role == UserRole.ADMIN:
        recent_events = (
            AuditEvent.query.order_by(AuditEvent.created_at.desc()).limit(15).all()
        )
    else:
        authorized_ids = [i.id for i in recent_incidents]
        recent_events = (
            AuditEvent.query.filter(
                AuditEvent.entity_type == "INCIDENT",
                AuditEvent.entity_id.in_(authorized_ids),
            )
            .order_by(AuditEvent.created_at.desc())
            .limit(15)
            .all()
            if authorized_ids
            else []
        )

    return (
        jsonify(
            {
                "data": {
                    "recent_incidents": [i.to_dict() for i in recent_incidents],
                    "recent_events": [e.to_dict() for e in recent_events],
                }
            }
        ),
        200,
    )