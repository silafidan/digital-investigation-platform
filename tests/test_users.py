
def test_create_user(client):
    response = client.post(
        "/users/",
        json={
            "email": "new@example.com",
            "password": "Test123!",
            "role": "admin"
        }
    )

    assert response.status_code == 201

    data = response.json()
    assert data["email"] == "new@example.com"
    assert data["role"] == "investigator"
    assert "password" not in data
    assert "password_hash" not in data


def test_get_users(client):
    client.post(
        "/users/",
        json={
            "email": "list@example.com",
            "password": "Test123!"
        }
    )

    login_response = client.post(
        "/auth/login",
        json={
            "email": "list@example.com",
            "password": "Test123!"
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    response = client.get(
        "/users/",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["email"] == "list@example.com"


def test_duplicate_email(client):
    payload = {
        "email": "duplicate@example.com",
        "password": "Test123!"
    }

    first_response = client.post("/users/", json=payload)
    second_response = client.post("/users/", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_user_not_found(client):
    response = client.get("/users/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Kullanıcı bulunamadı."
