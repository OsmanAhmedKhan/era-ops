from flask import Blueprint, g, jsonify, request
from app.core.extensions import db
from app.models.notification import Notification
from app.security.auth import require_auth

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/v1/notifications")


@notifications_bp.get("")
@require_auth
def list_notifications():
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)

    base_query = Notification.query.filter_by(recipient_id=g.current_user.id)
    unread_count = base_query.filter_by(is_read=False).count()
    pagination = base_query.order_by(Notification.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return (
        jsonify(
            {
                "data": [n.to_dict() for n in pagination.items],
                "meta": {
                    "unread_count": unread_count,
                    "page": pagination.page,
                    "per_page": pagination.per_page,
                    "total": pagination.total,
                    "pages": pagination.pages,
                },
            }
        ),
        200,
    )


@notifications_bp.patch("/<string:notification_id>/read")
@require_auth
def mark_as_read(notification_id: str):
    notif = db.session.get(Notification, notification_id)
    if not notif:
        return (
            jsonify({"error": {"code": "NOT_FOUND", "message": "Notification not found."}}),
            404,
        )
    if notif.recipient_id != g.current_user.id:
        return (
            jsonify({"error": {"code": "FORBIDDEN", "message": "Access denied."}}),
            403,
        )

    notif.is_read = True
    db.session.commit()
    return jsonify({"data": notif.to_dict()}), 200


@notifications_bp.post("/read-all")
@require_auth
def mark_all_as_read():
    Notification.query.filter_by(
        recipient_id=g.current_user.id, is_read=False
    ).update({"is_read": True})
    db.session.commit()
    return jsonify({"data": {"status": "ok"}}), 200