import pytest

from app.extensions import db as _db
from app.models.user import User
from app.models.group import Group, GroupMember
from app.models.expense import Expense, ExpenseSplit


@pytest.fixture
def group_with_expense(client, auth_headers):
    """Set up 3 members and one $30 expense paid by Alice."""
    # Register all 3 users and get their auth headers
    alice_headers = auth_headers("alice@test.com", "Alice")
    bob_headers = auth_headers("bob@test.com", "Bob")
    charlie_headers = auth_headers("charlie@test.com", "Charlie")

    # Alice creates a group
    resp = client.post(
        "/api/groups",
        json={"name": "Test Group"},
        headers=alice_headers,
    )
    group_id = resp.get_json()["id"]

    # Get user IDs from the database
    alice = User.query.filter_by(email="alice@test.com").first()
    bob = User.query.filter_by(email="bob@test.com").first()
    charlie = User.query.filter_by(email="charlie@test.com").first()

    # Add Bob and Charlie to the group
    _db.session.add(GroupMember(group_id=group_id, user_id=bob.id))
    _db.session.add(GroupMember(group_id=group_id, user_id=charlie.id))
    _db.session.commit()

    # Alice creates a $30 expense
    resp = client.post(
        f"/api/groups/{group_id}/expenses",
        json={"amount": 3000, "description": "Dinner"},
        headers=alice_headers,
    )
    assert resp.status_code == 201

    return {
        "group_id": group_id,
        "alice": alice,
        "bob": bob,
        "charlie": charlie,
        "alice_headers": alice_headers,
        "bob_headers": bob_headers,
        "charlie_headers": charlie_headers,
    }


class TestBalancesRoute:
    def test_get_balances(self, client, group_with_expense):
        data = group_with_expense
        resp = client.get(
            f"/api/groups/{data['group_id']}/balances",
            headers=data["alice_headers"],
        )
        assert resp.status_code == 200

        balances = resp.get_json()
        assert len(balances) == 3

        total = sum(b["balance"] for b in balances)
        assert total == 0


class TestSettlementsRoute:
    def test_get_settlements(self, client, group_with_expense):
        data = group_with_expense
        resp = client.get(
            f"/api/groups/{data['group_id']}/settlements",
            headers=data["alice_headers"],
        )
        assert resp.status_code == 200

        settlements = resp.get_json()
        assert len(settlements) == 2

        for s in settlements:
            assert s["to_id"] == data["alice"].id
            assert s["amount"] == 1000


class TestPaymentsRoute:
    def test_record_payment(self, client, group_with_expense):
        data = group_with_expense
        resp = client.post(
            f"/api/groups/{data['group_id']}/payments",
            json={"paid_to": data["alice"].id, "amount": 1000},
            headers=data["bob_headers"],
        )
        assert resp.status_code == 201

        payment = resp.get_json()
        assert payment["paid_by"] == data["bob"].id
        assert payment["paid_to"] == data["alice"].id
        assert payment["amount"] == 1000

        # Verify balances updated: Bob should now be at 0
        resp = client.get(
            f"/api/groups/{data['group_id']}/balances",
            headers=data["bob_headers"],
        )
        balances = {b["user_id"]: b["balance"] for b in resp.get_json()}
        assert balances[data["bob"].id] == 0

    def test_payment_to_self_rejected(self, client, group_with_expense):
        data = group_with_expense
        resp = client.post(
            f"/api/groups/{data['group_id']}/payments",
            json={"paid_to": data["alice"].id, "amount": 500},
            headers=data["alice_headers"],
        )
        assert resp.status_code == 400

    def test_payment_to_non_member_rejected(self, client, group_with_expense):
        data = group_with_expense
        resp = client.post(
            f"/api/groups/{data['group_id']}/payments",
            json={"paid_to": 9999, "amount": 500},
            headers=data["alice_headers"],
        )
        assert resp.status_code == 404
