from flask import Blueprint, g, jsonify, request
from marshmallow import ValidationError
from sqlalchemy import or_
from app.models.incident import (
    Category,
    Incident,
    IncidentStatus,
    PriorityLevel,
    SeverityLevel,
)
from app.models.user import UserRole
from app.schemas.incident import (
    AssignIncidentSchema,
    CreateIncidentSchema,
    ReopenIncidentSchema,
    ResolveIncidentSchema,
    TransitionStatusSchema,
    UpdateIncidentSchema,
)
from app.security.auth import require_auth, require_role
from app.services import incident_service as svc

incidents_bp = Blueprint("incidents", __name__, url_prefix="/api/v1")

create_schema = CreateIncidentSchema()
update_schema = UpdateIncidentSchema()
assign_schema = AssignIncidentSchema()
status_schema = TransitionStatusSchema()
resolve_schema = ResolveIncidentSchema()
reopen_schema = ReopenIncidentSchema()


def _service_error_response(err: svc.ServiceError):
    return jsonify({"error": {"code": err.code, "message": err.message}}), err.status_code


@incidents_bp.get("/categories")
@require_auth
def list_categories():
    categories = Category.query.filter_by(is_active=True).order_by(Category.name.asc()).all()
    return jsonify({"data": [c.to_dict() for c in categories]}), 200


@incidents_bp.get("/incidents")
@require_auth
def list_incidents():
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)

    query = Incident.query

    # Role-based visibility scoping
    if g.current_user.role == UserRole.REPORTER:
        query = query.filter(Incident.reporter_id == g.current_user.id)

    # Search by incident_number or title
    q = (request.args.get("q") or "").strip()
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Incident.incident_number.ilike(pattern),
                Incident.title.ilike(pattern),
            )
        )

    # Exact filters
    try:
        if status := request.args.get("status"):
            query = query.filter(Incident.status == IncidentStatus(status))
        if severity := request.args.get("severity"):
            query = query.filter(Incident.severity == SeverityLevel(severity))
        if priority := request.args.get("priority"):
            query = query.filter(Incident.priority == PriorityLevel(priority))
    except ValueError:
        return (
            jsonify({"error": {"code": "VALIDATION_ERROR", "message": "Invalid filter value."}}),
            400,
        )

    if category_id := request.args.get("category_id"):
        query = query.filter(Incident.category_id == category_id)
    if assignee_id := request.args.get("assignee_id"):
        query = query.filter(Incident.assignee_id == assignee_id)
    if reporter_id := request.args.get("reporter_id"):
        if g.current_user.role != UserRole.REPORTER:
            query = query.filter(Incident.reporter_id == reporter_id)

    # Safe allowlisted sorting
    sort_by = request.args.get("sort_by", "created_at")
    sort_order = request.args.get("sort_order", "desc")
    sort_column = Incident.updated_at if sort_by == "updated_at" else Incident.created_at
    query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return (
        jsonify(
            {
                "data": [i.to_dict() for i in pagination.items],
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


@incidents_bp.post("/incidents")
@require_auth
def create_incident():
    payload = request.get_json(silent=True) or {}
    try:
        validated = create_schema.load(payload)
        incident = svc.create_incident(g.current_user, validated)
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid incident payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )
    except svc.ServiceError as err:
        return _service_error_response(err)

    return jsonify({"data": incident.to_dict()}), 201


@incidents_bp.get("/incidents/<string:incident_id>")
@require_auth
def get_incident(incident_id: str):
    try:
        incident = svc.get_authorized_incident(g.current_user, incident_id)
    except svc.ServiceError as err:
        return _service_error_response(err)
    return jsonify({"data": incident.to_dict()}), 200


@incidents_bp.patch("/incidents/<string:incident_id>")
@require_auth
def update_incident(incident_id: str):
    payload = request.get_json(silent=True) or {}
    try:
        validated = update_schema.load(payload)
        incident = svc.update_incident(g.current_user, incident_id, validated)
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid incident update payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )
    except svc.ServiceError as err:
        return _service_error_response(err)

    return jsonify({"data": incident.to_dict()}), 200


@incidents_bp.post("/incidents/<string:incident_id>/assign")
@require_role(UserRole.ADMIN)
def assign_incident(incident_id: str):
    payload = request.get_json(silent=True) or {}
    try:
        validated = assign_schema.load(payload)
        incident = svc.assign_incident(
            g.current_user, incident_id, validated["assignee_id"], validated["version"]
        )
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid assignment payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )
    except svc.ServiceError as err:
        return _service_error_response(err)

    return jsonify({"data": incident.to_dict()}), 200


@incidents_bp.post("/incidents/<string:incident_id>/status")
@require_auth
def transition_status(incident_id: str):
    payload = request.get_json(silent=True) or {}
    try:
        validated = status_schema.load(payload)
        incident = svc.transition_status(
            g.current_user, incident_id, validated["status"], validated["version"]
        )
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid status transition payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )
    except svc.ServiceError as err:
        return _service_error_response(err)

    return jsonify({"data": incident.to_dict()}), 200


@incidents_bp.post("/incidents/<string:incident_id>/resolve")
@require_auth
def resolve_incident(incident_id: str):
    payload = request.get_json(silent=True) or {}
    try:
        validated = resolve_schema.load(payload)
        incident = svc.resolve_incident(
            g.current_user,
            incident_id,
            validated["resolution_summary"],
            validated["version"],
        )
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid resolution payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )
    except svc.ServiceError as err:
        return _service_error_response(err)

    return jsonify({"data": incident.to_dict()}), 200


@incidents_bp.post("/incidents/<string:incident_id>/reopen")
@require_auth
def reopen_incident(incident_id: str):
    payload = request.get_json(silent=True) or {}
    try:
        validated = reopen_schema.load(payload)
        incident = svc.reopen_incident(
            g.current_user, incident_id, validated["reason"], validated["version"]
        )
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid reopen payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )
    except svc.ServiceError as err:
        return _service_error_response(err)

    return jsonify({"data": incident.to_dict()}), 200