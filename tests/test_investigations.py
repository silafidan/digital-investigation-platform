
def get_auth_headers(client, test_user):
    login_response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "Test123!",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def test_create_investigation(client, test_user):
    headers = get_auth_headers(client, test_user)

    response = client.post(
        "/investigations/",
        json={
            "title": "Test incelemesi",
            "description": "Otomatik test kaydı.",
        },
        headers=headers,
    )

    assert response.status_code == 201

    data = response.json()
    assert data["title"] == "Test incelemesi"
    assert data["description"] == "Otomatik test kaydı."
    assert data["status"] == "pending"
    assert data["created_by"] == test_user.id


def test_get_investigations(client, test_user):
    headers = get_auth_headers(client, test_user)

    client.post(
        "/investigations/",
        json={"title": "Liste testi"},
        headers=headers,
    )

    response = client.get(
        "/investigations/",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Liste testi"


def test_get_investigation_by_id(client, test_user):
    headers = get_auth_headers(client, test_user)

    create_response = client.post(
        "/investigations/",
        json={"title": "Detay testi"},
        headers=headers,
    )

    investigation_id = create_response.json()["id"]

    response = client.get(
        f"/investigations/{investigation_id}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Detay testi"


def test_get_investigation_not_found(client, test_user):
    headers = get_auth_headers(client, test_user)

    response = client.get(
        "/investigations/999",
        headers=headers,
    )

    assert response.status_code == 404


def test_update_investigation_status(client, test_user):
    headers = get_auth_headers(client, test_user)

    create_response = client.post(
        "/investigations/",
        json={"title": "Durum güncelleme testi"},
        headers=headers,
    )

    investigation_id = create_response.json()["id"]

    response = client.patch(
        f"/investigations/{investigation_id}",
        json={"status": "in_progress"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_update_investigation_invalid_status(client, test_user):
    headers = get_auth_headers(client, test_user)

    create_response = client.post(
        "/investigations/",
        json={"title": "Geçersiz durum testi"},
        headers=headers,
    )

    investigation_id = create_response.json()["id"]

    response = client.patch(
        f"/investigations/{investigation_id}",
        json={"status": "wrong_value"},
        headers=headers,
    )

    assert response.status_code == 422


def test_get_investigations_without_token(client):
    response = client.get("/investigations/")

    assert response.status_code == 401



def test_user_cannot_access_another_users_investigation(client, test_user):
    # Birinci kullanıcı giriş yapar.
    user_a_headers = get_auth_headers(client, test_user)

    # Birinci kullanıcı inceleme kaydı oluşturur.
    create_response = client.post(
        "/investigations/",
        json={"title": "Kullanıcı A'nın incelemesi"},
        headers=user_a_headers,
    )

    investigation_id = create_response.json()["id"]

    # İkinci kullanıcı oluşturulur.
    second_user_response = client.post(
        "/users/",
        json={
            "email": "userb@example.com",
            "password": "Test123!",
        },
    )

    assert second_user_response.status_code == 201

    # İkinci kullanıcı giriş yapar.
    second_user = type(
        "TestUser",
        (),
        {"email": "userb@example.com"},
    )()

    user_b_headers = get_auth_headers(client, second_user)

    # İkinci kullanıcı birinci kullanıcının kaydını görüntülemeye çalışır.
    response = client.get(
        f"/investigations/{investigation_id}",
        headers=user_b_headers,
    )

    assert response.status_code == 404


def test_user_cannot_update_another_users_investigation(client, test_user):
    user_a_headers = get_auth_headers(client, test_user)

    create_response = client.post(
        "/investigations/",
        json={"title": "Güncelleme güvenlik testi"},
        headers=user_a_headers,
    )

    investigation_id = create_response.json()["id"]

    # İkinci kullanıcı oluşturulur.
    client.post(
        "/users/",
        json={
            "email": "userc@example.com",
            "password": "Test123!",
        },
    )

    second_user = type(
        "TestUser",
        (),
        {"email": "userc@example.com"},
    )()

    user_b_headers = get_auth_headers(client, second_user)

    # İkinci kullanıcı kaydın durumunu değiştirmeye çalışır.
    response = client.patch(
        f"/investigations/{investigation_id}",
        json={"status": "completed"},
        headers=user_b_headers,
    )

    assert response.status_code == 404

