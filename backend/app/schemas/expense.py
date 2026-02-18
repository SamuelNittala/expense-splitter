from marshmallow import Schema, fields, validate


class CreateExpenseSchema(Schema):
    amount = fields.Integer(required=True, validate=validate.Range(min=1))
    description = fields.String(
        required=True, validate=validate.Length(min=1, max=500)
    )


class SplitResponseSchema(Schema):
    user_id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True, attribute="user.name")
    amount = fields.Integer(dump_only=True)


class ExpenseResponseSchema(Schema):
    id = fields.Integer(dump_only=True)
    group_id = fields.Integer(dump_only=True)
    paid_by = fields.Integer(dump_only=True)
    payer_name = fields.Method("get_payer_name")
    amount = fields.Integer(dump_only=True)
    description = fields.String(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    splits = fields.Nested(SplitResponseSchema, many=True, dump_only=True)

    def get_payer_name(self, obj):
        return obj.payer.name
