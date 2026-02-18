class TestRegisterRoute:
    def test_success(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["email"] == "alice@example.com"
        assert data["name"] == "Alice"
        assert "password" not in data
        assert "password_hash" not in data

    def test_invalid_email(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "not-an-email",
            "password": "password123",
            "name": "Alice",
        })
        assert resp.status_code == 400

    def test_short_password(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "short",
            "name": "Alice",
        })
        assert resp.status_code == 400

    def test_duplicate_email(self, client):
        client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        resp = client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password456",
            "name": "Alice2",
        })
        assert resp.status_code == 409


class TestLoginRoute:
    def test_success_with_token(self, client):
        client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        resp = client.post("/api/auth/login", json={
            "email": "alice@example.com",
            "password": "password123",
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert "token" in data
        assert isinstance(data["token"], str)

    def test_wrong_password(self, client):
        client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        resp = client.post("/api/auth/login", json={
            "email": "alice@example.com",
            "password": "wrongpassword",
        })
        assert resp.status_code == 401


class TestMeRoute:
    def test_authenticated(self, client, auth_headers):
        headers = auth_headers()
        resp = client.get("/api/auth/me", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["email"] == "alice@example.com"
        assert data["name"] == "Alice"
        assert "password" not in data
        assert "password_hash" not in data

    def test_unauthenticated(self, client):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401
