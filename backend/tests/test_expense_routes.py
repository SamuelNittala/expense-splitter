import pytest


@pytest.fixture
def group_with_members(client, auth_headers):
    """Create a group with Alice, Bob, and Charlie."""
    headers_alice = auth_headers("alice@example.com", "Alice")
    auth_headers("bob@example.com", "Bob")
    auth_headers("charlie@example.com", "Charlie")

    resp = client.post("/api/groups", json={"name": "Trip"}, headers=headers_alice)
    group_id = resp.get_json()["id"]

    client.post(
        f"/api/groups/{group_id}/members",
        json={"email": "bob@example.com"},
        headers=headers_alice,
    )
    client.post(
        f"/api/groups/{group_id}/members",
        json={"email": "charlie@example.com"},
        headers=headers_alice,
    )

    return {"group_id": group_id, "headers_alice": headers_alice}


class TestCreateExpense:
    def test_create_expense_equal_split(self, client, group_with_members):
        gid = group_with_members["group_id"]
        headers = group_with_members["headers_alice"]

        resp = client.post(
            f"/api/groups/{gid}/expenses",
            json={"amount": 3000, "description": "Dinner"},
            headers=headers,
        )
        assert resp.status_code == 201

        data = resp.get_json()
        assert data["amount"] == 3000
        assert data["description"] == "Dinner"
        assert len(data["splits"]) == 3
        assert sum(s["amount"] for s in data["splits"]) == 3000

    def test_create_expense_as_non_member(self, client, group_with_members, auth_headers):
        gid = group_with_members["group_id"]
        headers_dave = auth_headers("dave@example.com", "Dave")

        resp = client.post(
            f"/api/groups/{gid}/expenses",
            json={"amount": 1000, "description": "Taxi"},
            headers=headers_dave,
        )
        assert resp.status_code == 403

    def test_create_expense_zero_amount(self, client, group_with_members):
        gid = group_with_members["group_id"]
        headers = group_with_members["headers_alice"]

        resp = client.post(
            f"/api/groups/{gid}/expenses",
            json={"amount": 0, "description": "Nothing"},
            headers=headers,
        )
        assert resp.status_code == 400


class TestListExpenses:
    def test_list_expenses(self, client, group_with_members):
        gid = group_with_members["group_id"]
        headers = group_with_members["headers_alice"]

        client.post(
            f"/api/groups/{gid}/expenses",
            json={"amount": 1000, "description": "Lunch"},
            headers=headers,
        )
        client.post(
            f"/api/groups/{gid}/expenses",
            json={"amount": 2000, "description": "Dinner"},
            headers=headers,
        )

        resp = client.get(f"/api/groups/{gid}/expenses", headers=headers)
        assert resp.status_code == 200

        data = resp.get_json()
        assert len(data) == 2


class TestDeleteExpense:
    def test_delete_expense(self, client, group_with_members):
        gid = group_with_members["group_id"]
        headers = group_with_members["headers_alice"]

        resp = client.post(
            f"/api/groups/{gid}/expenses",
            json={"amount": 1500, "description": "Coffee"},
            headers=headers,
        )
        expense_id = resp.get_json()["id"]

        resp = client.delete(
            f"/api/groups/{gid}/expenses/{expense_id}", headers=headers
        )
        assert resp.status_code == 200

        # Verify it's gone
        resp = client.get(f"/api/groups/{gid}/expenses", headers=headers)
        assert len(resp.get_json()) == 0
