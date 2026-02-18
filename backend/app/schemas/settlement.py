from marshmallow import Schema, fields, validate


class RecordPaymentSchema(Schema):
    paid_to = fields.Integer(required=True)
    amount = fields.Integer(required=True, validate=validate.Range(min=1))


class PaymentResponseSchema(Schema):
    id = fields.Integer(dump_only=True)
    paid_by = fields.Integer(dump_only=True)
    paid_to = fields.Integer(dump_only=True)
    amount = fields.Integer(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
