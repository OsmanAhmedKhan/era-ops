from flask import Blueprint, g, jsonify, request
from marshmallow import Schema, ValidationError, fields, validate
from app.core.extensions import db
from app.models.audit import AuditEvent
from app.models.comment import Comment
from app.services import incident_service as svc
from app.services.notification_service import create_notification
from app.security.auth import require_auth

comments_bp = Blueprint("comments", __name__, url_prefix="/api/v1/incidents")


class CreateCommentSchema(Schema):
    content = fields.Str(required=True, validate=validate.Length(min=1, max=3000))


create_comment_schema = CreateCommentSchema()


@comments_bp.get("/<string:incident_id>/comments")
@require_auth
def list_comments(incident_id: str):
    try:
        incident = svc.get_authorized_incident(g.current_user, incident_id)
    except svc.ServiceError as err:
        return jsonify({"error": {"code": err.code, "message": err.message}}), err.status_code

    comments = (
        Comment.query.filter_by(incident_id=incident.id)
        .order_by(Comment.created_at.asc())
        .all()
    )
    return jsonify({"data": [c.to_dict() for c in comments]}), 200


@comments_bp.post("/<string:incident_id>/comments")
@require_auth
def add_comment(incident_id: str):
    try:
        incident = svc.get_authorized_incident(g.current_user, incident_id)
    except svc.ServiceError as err:
        return jsonify({"error": {"code": err.code, "message": err.message}}), err.status_code

    payload = request.get_json(silent=True) or {}
    try:
        validated = create_comment_schema.load(payload)
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid comment payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )

    comment = Comment(
        incident_id=incident.id,
        author_id=g.current_user.id,
        content=validated["content"].strip(),
    )
    db.session.add(comment)
    db.session.flush()

    db.session.add(
        AuditEvent(
            actor_id=g.current_user.id,
            action="COMMENT_ADDED",
            entity_type="INCIDENT",
            entity_id=incident.id,
            new_state={"comment_id": comment.id},
        )
    )

    for recipient_id in {incident.reporter_id, incident.assignee_id}:
        if recipient_id:
            create_notification(
                recipient_id=recipient_id,
                notification_type="COMMENT_ADDED",
                message=f"New comment on {incident.incident_number} by {g.current_user.display_name}.",
                incident_id=incident.id,
                actor_id=g.current_user.id,
            )

    db.session.commit()
    return jsonify({"data": comment.to_dict()}), 201