def test_app_creates_successfully(app):
    assert app is not None
    assert app.config["TESTING"] is True


def test_404_returns_json(client):
    response = client.get("/nonexistent")
    assert response.status_code == 404
    data = response.get_json()
    assert data["error"]["code"] == "NOT_FOUND"
