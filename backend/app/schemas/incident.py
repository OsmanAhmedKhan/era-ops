from marshmallow import Schema, fields, validate
from app.models.incident import IncidentStatus, PriorityLevel, SeverityLevel


class CreateIncidentSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=5, max=200))
    description = fields.Str(required=True, validate=validate.Length(min=10, max=5000))
    category_id = fields.Str(required=True)
    severity = fields.Str(
        required=True, validate=validate.OneOf([s.value for s in SeverityLevel])
    )
    priority = fields.Str(
        required=True, validate=validate.OneOf([p.value for p in PriorityLevel])
    )
    due_date = fields.DateTime(load_default=None, allow_none=True)


class UpdateIncidentSchema(Schema):
    version = fields.Int(required=True, validate=validate.Range(min=1))
    title = fields.Str(validate=validate.Length(min=5, max=200))
    description = fields.Str(validate=validate.Length(min=10, max=5000))
    category_id = fields.Str()
    severity = fields.Str(validate=validate.OneOf([s.value for s in SeverityLevel]))
    priority = fields.Str(validate=validate.OneOf([p.value for p in PriorityLevel]))
    due_date = fields.DateTime(allow_none=True)


class AssignIncidentSchema(Schema):
    version = fields.Int(required=True, validate=validate.Range(min=1))
    assignee_id = fields.Str(required=True, allow_none=True)


class TransitionStatusSchema(Schema):
    version = fields.Int(required=True, validate=validate.Range(min=1))
    status = fields.Str(
        required=True,
        validate=validate.OneOf(
            [
                IncidentStatus.ACKNOWLEDGED.value,
                IncidentStatus.IN_PROGRESS.value,
                IncidentStatus.CLOSED.value,
            ]
        ),
    )


class ResolveIncidentSchema(Schema):
    version = fields.Int(required=True, validate=validate.Range(min=1))
    resolution_summary = fields.Str(
        required=True, validate=validate.Length(min=10, max=3000)
    )


class ReopenIncidentSchema(Schema):
    version = fields.Int(required=True, validate=validate.Range(min=1))
    reason = fields.Str(required=True, validate=validate.Length(min=5, max=1000))