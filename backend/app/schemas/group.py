from marshmallow import Schema, fields, validate


class CreateGroupSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=255))


class AddMemberSchema(Schema):
    email = fields.Email(required=True)


class MemberResponseSchema(Schema):
    user_id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True, attribute="user.name")
    email = fields.String(dump_only=True, attribute="user.email")
    joined_at = fields.DateTime(dump_only=True)


class GroupResponseSchema(Schema):
    id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)
    created_by = fields.Integer(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    members = fields.Nested(MemberResponseSchema, many=True, dump_only=True)


class GroupListSchema(Schema):
    id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    member_count = fields.Method("get_member_count")

    def get_member_count(self, obj):
        return len(obj.members)
