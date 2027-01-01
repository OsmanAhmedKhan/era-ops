from marshmallow import Schema, fields, validate
from app.models.user import UserRole


class UpdateOwnProfileSchema(Schema):
    display_name = fields.Str(
        required=True, validate=validate.Length(min=2, max=120)
    )


class UpdateUserRoleSchema(Schema):
    role = fields.Str(
        required=True,
        validate=validate.OneOf([r.value for r in UserRole]),
    )