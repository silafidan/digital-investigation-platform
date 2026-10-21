
def test_login_success(client, test_user):
    # Doğru e-posta ve parola ile giriş denenir
    response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "Test123!",
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, test_user):
    # Yanlış parola ile giriş reddedilmelidir
    response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "Wrong123!",
        },
    )

    assert response.status_code == 401


def test_login_unknown_email(client):
    # Kayıtlı olmayan e-posta ile giriş reddedilmelidir
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "Test123!",
        },
    )

    assert response.status_code == 401


def test_me_with_valid_token(client, test_user):
    # Önce giriş yapılarak token alınır
    login_response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "Test123!",
        },
    )

    token = login_response.json()["access_token"]

    # Token ile korumalı endpoint çağrılır
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == test_user.email
    assert "password_hash" not in response.json()


def test_me_without_token(client):
    # Token gönderilmeden erişim reddedilmelidir
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_with_invalid_token(client):
    # Geçersiz token ile erişim reddedilmelidir
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401
