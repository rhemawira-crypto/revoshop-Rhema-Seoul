import uuid

from app import db
from models import User
from routes.decorators import generate_token


def test_register_success(client):
    response = client.post("/users", json={
        "username": "newuser",
        "name": "New User",
        "email": "new@example.com",
        "password": "Password123",
    })

    assert response.status_code == 201
    body = response.get_json()
    assert body["user"]["id"]
    assert body["user"]["role"] == "customer"


def test_register_role_cannot_be_overridden(client):
    response = client.post("/users", json={
        "username": "newuser",
        "name": "New User",
        "email": "new@example.com",
        "password": "Password123",
        "role": "admin",
    })

    assert response.status_code == 201
    assert response.get_json()["user"]["role"] == "customer"


def test_register_missing_username(client):
    response = client.post("/users", json={
        "name": "New User",
        "email": "new@example.com",
        "password": "Password123",
    })

    assert response.status_code == 400


def test_register_missing_email(client):
    response = client.post("/users", json={
        "username": "newuser",
        "name": "New User",
        "password": "Password123",
    })

    assert response.status_code == 400


def test_register_password_too_short(client):
    response = client.post("/users", json={
        "username": "newuser",
        "name": "New User",
        "email": "new@example.com",
        "password": "123",
    })

    assert response.status_code == 400


def test_register_duplicate_email(client, sample_user):
    response = client.post("/users", json={
        "username": "anotheruser",
        "name": "Another User",
        "email": sample_user.email,
        "password": "Password123",
    })

    assert response.status_code == 409


def test_register_duplicate_username(client, sample_user):
    response = client.post("/users", json={
        "username": sample_user.username,
        "name": "Another User",
        "email": "another@example.com",
        "password": "Password123",
    })

    assert response.status_code == 409


def test_register_invalid_json_body(client):
    response = client.post("/users", json=["not", "object"])

    assert response.status_code == 400


def test_get_users_empty(client, admin_headers):
    response = client.get("/users", headers=admin_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 1
    assert len(body["users"]) == 1
    assert body["users"][0]["role"] == "admin"


def test_get_users_returns_created(client, sample_user, admin_headers):
    response = client.get("/users", headers=admin_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 2
    assert len(body["users"]) == 2
    assert all(user["orders_count"] == 0 for user in body["users"])


def test_get_users_forbidden_for_customer(client, auth_headers):
    response = client.get("/users", headers=auth_headers)

    assert response.status_code == 403


def test_get_user_by_id_success(client, sample_user, auth_headers):
    response = client.get(f"/users/{sample_user.id}", headers=auth_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["user"]["id"] == str(sample_user.id)
    assert body["user"]["username"] == "testuser"
    assert body["user"]["name"] == "Test User"
    assert body["user"]["email"] == "test@example.com"
    assert body["user"]["role"] == "customer"


def test_get_user_by_id_not_found(client, admin_headers):
    response = client.get(f"/users/{uuid.uuid4()}", headers=admin_headers)

    assert response.status_code == 404


def test_get_user_by_id_invalid_uuid(client, auth_headers):
    response = client.get("/users/abc123", headers=auth_headers)

    assert response.status_code == 400


def test_get_user_by_id_forbidden_for_other_customer(
    client,
    sample_user,
):
    other_user = User(
        username="otheruser",
        email="other@example.com",
        name="Other User",
        role="customer",
    )
    other_user.set_password("Password123")
    db.session.add(other_user)
    db.session.commit()

    token = generate_token(other_user)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get(f"/users/{sample_user.id}", headers=headers)

    assert response.status_code == 403


def test_get_user_by_id_admin_can_access_any(
    client,
    sample_user,
    admin_headers,
):
    response = client.get(f"/users/{sample_user.id}", headers=admin_headers)

    assert response.status_code == 200
    assert response.get_json()["user"]["id"] == str(sample_user.id)


def test_login_success(client, sample_user):
    response = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "TestPass123",
    })

    assert response.status_code == 200
    assert "user" in response.get_json()


def test_login_wrong_password(client, sample_user):
    response = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "WrongPass123",
    })

    assert response.status_code == 401


def test_login_unknown_email(client):
    response = client.post("/auth/login", json={
        "email": "unknown@example.com",
        "password": "TestPass123",
    })

    assert response.status_code == 401


def test_login_missing_email(client):
    response = client.post("/auth/login", json={
        "password": "TestPass123",
    })

    assert response.status_code == 400


def test_login_missing_password(client):
    response = client.post("/auth/login", json={
        "email": "test@example.com",
    })

    assert response.status_code == 400
