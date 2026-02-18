class TestCreateGroup:
    def test_create_group(self, client, auth_headers):
        headers = auth_headers("alice@example.com", "Alice")
        resp = client.post(
            "/api/groups",
            json={"name": "Trip to Paris"},
            headers=headers,
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["name"] == "Trip to Paris"
        assert data["id"] is not None
        assert len(data["members"]) == 1
        assert data["members"][0]["email"] == "alice@example.com"

    def test_create_group_unauthenticated(self, client):
        resp = client.post("/api/groups", json={"name": "Trip"})
        assert resp.status_code == 401

    def test_create_group_missing_name(self, client, auth_headers):
        headers = auth_headers()
        resp = client.post("/api/groups", json={}, headers=headers)
        assert resp.status_code == 400


class TestListGroups:
    def test_list_own_groups(self, client, auth_headers):
        headers = auth_headers("alice@example.com", "Alice")
        client.post("/api/groups", json={"name": "Group A"}, headers=headers)
        client.post("/api/groups", json={"name": "Group B"}, headers=headers)

        resp = client.get("/api/groups", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data) == 2
        assert data[0]["member_count"] == 1

    def test_list_excludes_non_member_groups(self, client, auth_headers):
        alice_h = auth_headers("alice@example.com", "Alice")
        bob_h = auth_headers("bob@example.com", "Bob")
        client.post("/api/groups", json={"name": "Alice Only"}, headers=alice_h)

        resp = client.get("/api/groups", headers=bob_h)
        assert resp.status_code == 200
        assert len(resp.get_json()) == 0


class TestGetGroupDetail:
    def test_get_group_detail(self, client, auth_headers):
        headers = auth_headers("alice@example.com", "Alice")
        create_resp = client.post(
            "/api/groups", json={"name": "Detail Group"}, headers=headers
        )
        group_id = create_resp.get_json()["id"]

        resp = client.get(f"/api/groups/{group_id}", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["name"] == "Detail Group"
        assert len(data["members"]) == 1

    def test_get_group_as_non_member(self, client, auth_headers):
        alice_h = auth_headers("alice@example.com", "Alice")
        bob_h = auth_headers("bob@example.com", "Bob")
        create_resp = client.post(
            "/api/groups", json={"name": "Private"}, headers=alice_h
        )
        group_id = create_resp.get_json()["id"]

        resp = client.get(f"/api/groups/{group_id}", headers=bob_h)
        assert resp.status_code == 403


class TestAddMember:
    def test_add_member_by_email(self, client, auth_headers):
        alice_h = auth_headers("alice@example.com", "Alice")
        auth_headers("bob@example.com", "Bob")  # register Bob
        create_resp = client.post(
            "/api/groups", json={"name": "Shared"}, headers=alice_h
        )
        group_id = create_resp.get_json()["id"]

        resp = client.post(
            f"/api/groups/{group_id}/members",
            json={"email": "bob@example.com"},
            headers=alice_h,
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert len(data["members"]) == 2

    def test_add_nonexistent_user(self, client, auth_headers):
        headers = auth_headers("alice@example.com", "Alice")
        create_resp = client.post(
            "/api/groups", json={"name": "Solo"}, headers=headers
        )
        group_id = create_resp.get_json()["id"]

        resp = client.post(
            f"/api/groups/{group_id}/members",
            json={"email": "ghost@example.com"},
            headers=headers,
        )
        assert resp.status_code == 404

    def test_add_duplicate_member(self, client, auth_headers):
        headers = auth_headers("alice@example.com", "Alice")
        create_resp = client.post(
            "/api/groups", json={"name": "Dup"}, headers=headers
        )
        group_id = create_resp.get_json()["id"]

        resp = client.post(
            f"/api/groups/{group_id}/members",
            json={"email": "alice@example.com"},
            headers=headers,
        )
        assert resp.status_code == 409


class TestRemoveMember:
    def test_remove_member(self, client, auth_headers):
        alice_h = auth_headers("alice@example.com", "Alice")
        auth_headers("bob@example.com", "Bob")
        create_resp = client.post(
            "/api/groups", json={"name": "Removable"}, headers=alice_h
        )
        group_id = create_resp.get_json()["id"]

        # Add Bob
        client.post(
            f"/api/groups/{group_id}/members",
            json={"email": "bob@example.com"},
            headers=alice_h,
        )

        # Get Bob's user_id from group detail
        detail = client.get(f"/api/groups/{group_id}", headers=alice_h).get_json()
        bob_member = [m for m in detail["members"] if m["email"] == "bob@example.com"][0]

        resp = client.delete(
            f"/api/groups/{group_id}/members/{bob_member['user_id']}",
            headers=alice_h,
        )
        assert resp.status_code == 200

        # Verify Bob is gone
        detail = client.get(f"/api/groups/{group_id}", headers=alice_h).get_json()
        assert len(detail["members"]) == 1
