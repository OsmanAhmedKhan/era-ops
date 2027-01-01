from flask import Blueprint, g, jsonify, request
from marshmallow import ValidationError
from app.core.extensions import db
from app.models.audit import AuditEvent
from app.models.user import UserProfile, UserRole
from app.schemas.user import UpdateOwnProfileSchema, UpdateUserRoleSchema
from app.security.auth import require_auth, require_role

users_bp = Blueprint("users", __name__, url_prefix="/api/v1/users")

update_profile_schema = UpdateOwnProfileSchema()
update_role_schema = UpdateUserRoleSchema()


@users_bp.get("/me")
@require_auth
def get_me():
    return jsonify({"data": g.current_user.to_dict()}), 200


@users_bp.patch("/me")
@require_auth
def update_me():
    payload = request.get_json(silent=True) or {}
    try:
        validated = update_profile_schema.load(payload)
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid profile update payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )

    g.current_user.display_name = validated["display_name"].strip()
    db.session.commit()
    return jsonify({"data": g.current_user.to_dict()}), 200


@users_bp.get("")
@require_role(UserRole.ADMIN)
def list_users():
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)
    role_filter = request.args.get("role")

    query = UserProfile.query.order_by(UserProfile.created_at.desc())
    if role_filter:
        try:
            query = query.filter(UserProfile.role == UserRole(role_filter))
        except ValueError:
            return (
                jsonify(
                    {
                        "error": {
                            "code": "VALIDATION_ERROR",
                            "message": "Invalid role filter.",
                        }
                    }
                ),
                400,
            )

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return (
        jsonify(
            {
                "data": [u.to_dict() for u in pagination.items],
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


@users_bp.get("/<string:user_id>")
@require_role(UserRole.ADMIN)
def get_user(user_id: str):
    user = db.session.get(UserProfile, user_id)
    if not user:
        return (
            jsonify({"error": {"code": "NOT_FOUND", "message": "User not found."}}),
            404,
        )
    return jsonify({"data": user.to_dict()}), 200


@users_bp.patch("/<string:user_id>/role")
@require_role(UserRole.ADMIN)
def update_user_role(user_id: str):
    target_user = db.session.get(UserProfile, user_id)
    if not target_user:
        return (
            jsonify({"error": {"code": "NOT_FOUND", "message": "User not found."}}),
            404,
        )

    payload = request.get_json(silent=True) or {}
    try:
        validated = update_role_schema.load(payload)
    except ValidationError as err:
        return (
            jsonify(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid role payload.",
                        "details": err.messages,
                    }
                }
            ),
            422,
        )

    new_role = UserRole(validated["role"])
    old_role = target_user.role

    if old_role == new_role:
        return jsonify({"data": target_user.to_dict()}), 200

    # Prevent demoting the last remaining active administrator
    if old_role == UserRole.ADMIN and new_role != UserRole.ADMIN:
        admin_count = UserProfile.query.filter_by(
            role=UserRole.ADMIN, is_active=True
        ).count()
        if admin_count <= 1:
            return (
                jsonify(
                    {
                        "error": {
                            "code": "CONFLICT",
                            "message": "Cannot demote the last active administrator.",
                        }
                    }
                ),
                409,
            )

    target_user.role = new_role
    audit = AuditEvent(
        actor_id=g.current_user.id,
        action="ROLE_CHANGED",
        entity_type="USER",
        entity_id=target_user.id,
        previous_state={"role": old_role.value},
        new_state={"role": new_role.value},
    )
    db.session.add(audit)
    db.session.commit()

    return jsonify({"data": target_user.to_dict()}), 200