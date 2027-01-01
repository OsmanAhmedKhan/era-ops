from flask import Blueprint, g, jsonify, request
from app.models.audit import AuditEvent
from app.models.user import UserRole
from app.security.auth import require_auth, require_role
from app.services import incident_service as svc

audit_bp = Blueprint("audit", __name__, url_prefix="/api/v1")


@audit_bp.get("/incidents/<string:incident_id>/activity")
@require_auth
def get_incident_activity(incident_id: str):
    try:
        incident = svc.get_authorized_incident(g.current_user, incident_id)
    except svc.ServiceError as err:
        return jsonify({"error": {"code": err.code, "message": err.message}}), err.status_code

    events = (
        AuditEvent.query.filter_by(entity_type="INCIDENT", entity_id=incident.id)
        .order_by(AuditEvent.created_at.asc())
        .all()
    )
    return jsonify({"data": [e.to_dict() for e in events]}), 200


@audit_bp.get("/audit-logs")
@require_role(UserRole.ADMIN)
def list_audit_logs():
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 25, type=int), 1), 100)

    query = AuditEvent.query.order_by(AuditEvent.created_at.desc())
    if action := request.args.get("action"):
        query = query.filter(AuditEvent.action == action)
    if entity_type := request.args.get("entity_type"):
        query = query.filter(AuditEvent.entity_type == entity_type)
    if actor_id := request.args.get("actor_id"):
        query = query.filter(AuditEvent.actor_id == actor_id)

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return (
        jsonify(
            {
                "data": [e.to_dict() for e in pagination.items],
                "meta": {
                    "page": pagination.page,
                    "per_page": pagination.per_page,
                    "total": pagination.total,
                    "pages": pagination.pages,
                },
            }
        ),
        200,
    )