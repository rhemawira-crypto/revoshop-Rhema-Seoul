import uuid

from app import db
from models import User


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


def test_get_users_empty(client):
    response = client.get("/users")

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 0
    assert body["users"] == []


def test_get_users_returns_created(client, sample_user):
    response = client.get("/users")

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 1
    assert body["users"][0]["orders_count"] == 0


def test_get_user_by_id_success(client, sample_user):
    response = client.get(f"/users/{sample_user.id}")

    assert response.status_code == 200
    body = response.get_json()
    assert body["user"]["id"] == str(sample_user.id)
    assert body["user"]["username"] == "testuser"
    assert body["user"]["name"] == "Test User"
    assert body["user"]["email"] == "test@example.com"
    assert body["user"]["role"] == "customer"


def test_get_user_by_id_not_found(client):
    response = client.get(f"/users/{uuid.uuid4()}")

    assert response.status_code == 404


def test_get_user_by_id_invalid_uuid(client):
    response = client.get("/users/abc123")

    assert response.status_code == 400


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
