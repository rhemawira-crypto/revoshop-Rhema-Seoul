import datetime
import uuid

import jwt
import pytest

from app import db
from models import User
from routes.decorators import generate_token


def test_no_authorization_header(client):
    response = client.get("/products")

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authorization header is missing."


@pytest.mark.parametrize("authorization", ["Bearer", "Token abc", "Bearer a b"])
def test_malformed_authorization_headers(client, authorization):
    response = client.get(
        "/products",
        headers={"Authorization": authorization},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == (
        "Authorization header must be in the format: Bearer <token>."
    )


@pytest.mark.parametrize(
    "authorization_format",
    [
        lambda token: f"bearer {token}",
        lambda token: f"  Bearer   {token}  ",
    ],
)
def test_case_and_whitespace_authorization(
    client,
    sample_user,
    authorization_format,
):
    token = generate_token(sample_user)
    response = client.get(
        "/products",
        headers={"Authorization": authorization_format(token)},
    )

    assert response.status_code == 200


def test_expired_token(client, app, sample_user):
    now = datetime.datetime.now(datetime.timezone.utc)
    token = jwt.encode(
        {
            "sub": str(sample_user.id),
            "iat": now - datetime.timedelta(hours=5),
            "exp": now - datetime.timedelta(hours=1),
        },
        app.config["SECRET_KEY"],
        algorithm="HS256",
    )

    response = client.get(
        "/products",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Token has expired."


def test_token_without_sub(client, app, sample_user):
    now = datetime.datetime.now(datetime.timezone.utc)
    token = jwt.encode(
        {"iat": now, "exp": now + datetime.timedelta(hours=1)},
        app.config["SECRET_KEY"],
        algorithm="HS256",
    )

    response = client.get(
        "/products",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Token is invalid."


WRONG_SECRET = "this-is-a-wrong-secret-key-for-tests-only-0123456789"

def test_token_signed_with_different_secret(client, sample_user):
    now = datetime.datetime.now(datetime.timezone.utc)
    token = jwt.encode(
        {"sub": str(sample_user.id), "iat": now, "exp": now + datetime.timedelta(hours=1)},
        WRONG_SECRET,
        algorithm="HS256",
    )
    response = client.get("/products", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.get_json()["error"] == "Token is invalid."


def test_token_for_deleted_user(client, sample_user):
    token = generate_token(sample_user)
    db.session.delete(sample_user)
    db.session.commit()

    response = client.get(
        "/products",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == (
        "User associated with this token no longer exists."
    )


def test_user_access_by_role(
    client,
    sample_user,
    auth_headers,
    admin_headers,
):
    own_response = client.get(
        f"/users/{sample_user.id}",
        headers=auth_headers,
    )
    customer_random = client.get(
        f"/users/{uuid.uuid4()}",
        headers=auth_headers,
    )
    admin_random = client.get(
        f"/users/{uuid.uuid4()}",
        headers=admin_headers,
    )

    assert own_response.status_code == 200
    assert customer_random.status_code == 403
    assert admin_random.status_code == 404


@pytest.mark.parametrize(
    ("route", "suffix"),
    [
        ("/users", "users"),
        ("/auth/register", "auth"),
        ("/register", "register"),
    ],
)
def test_registration_routes_create_customer(client, route, suffix):
    response = client.post(
        route,
        json={
            "username": f"{suffix}_user",
            "name": "Registered User",
            "email": f"{suffix}@test.local",
            "password": "Password123",
        },
    )

    assert response.status_code == 201
    assert response.get_json()["user"]["role"] == "customer"


@pytest.mark.parametrize(
    ("route", "suffix"),
    [
        ("/users", "users_admin"),
        ("/auth/register", "auth_admin"),
        ("/register", "register_admin"),
    ],
)
def test_registration_role_cannot_be_admin(client, route, suffix):
    response = client.post(
        route,
        json={
            "username": f"{suffix}_user",
            "name": "Registered User",
            "email": f"{suffix}@test.local",
            "password": "Password123",
            "role": "admin",
        },
    )

    assert response.status_code == 201
    assert response.get_json()["user"]["role"] == "customer"


@pytest.mark.parametrize(
    "payload",
    [
        {
            "username": "invalid_email",
            "name": "Invalid Email",
            "email": "bad",
            "password": "Password123",
        },
        {
            "username": "u" * 51,
            "name": "Long Username",
            "email": "long_username@test.local",
            "password": "Password123",
        },
        {
            "username": "long_name",
            "name": "n" * 101,
            "email": "long_name@test.local",
            "password": "Password123",
        },
        {
            "username": "long_email",
            "name": "Long Email",
            "email": f"{'a' * 151}@test.local",
            "password": "Password123",
        },
        {
            "username": "short_password",
            "name": "Short Password",
            "email": "short_password@test.local",
            "password": "12345",
        },
        {
            "username": "missing_email",
            "name": "Missing Email",
            "password": "Password123",
        },
    ],
)
def test_auth_register_validation(client, payload):
    response = client.post("/auth/register", json=payload)

    assert response.status_code == 400


def test_login_returns_working_token(client, sample_user):
    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "TestPass123",
        },
    )

    assert response.status_code == 200
    token = response.get_json()["token"]
    products = client.get(
        "/products",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert products.status_code == 200


def test_admin_category_accepts_200_character_slug(
    client,
    admin_headers,
):
    response = client.post(
        "/categories",
        json={
            "name": "Long Slug Category",
            "slug": "s" * 200,
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert len(response.get_json()["category"]["slug"]) == 120


def test_create_admin_cli(app, reload):
    runner = app.test_cli_runner()
    password = "CliPassword123"
    result = runner.invoke(
        args=[
            "create-admin",
            "--username", "cli_admin",
            "--name", "CLI Admin",
            "--email", "cli_admin@test.local",
            "--password", password,
        ],
    )

    assert result.exit_code == 0
    assert "Admin created successfully." in result.output
    user = User.query.filter_by(email="cli_admin@test.local").first()
    assert reload(User, user.id).role == "admin"
    assert password not in result.output


def test_existing_customer_cli_promotion_aborted(app, sample_user):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=[
            "create-admin",
            "--username", "promote_admin",
            "--name", "Promote Admin",
            "--email", sample_user.email,
            "--password", "CliPassword123",
        ],
        input="\n",
    )

    assert result.exit_code == 1
    assert "Aborted!" in result.output
    db.session.expire_all()
    assert db.session.get(User, sample_user.id).role == "customer"


def test_existing_customer_cli_promotion_confirmed(app, sample_user):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=[
            "create-admin",
            "--username", "promote_confirmed",
            "--name", "Promote Confirmed",
            "--email", sample_user.email,
            "--password", "CliPassword123",
        ],
        input="y\n",
    )

    assert result.exit_code == 0
    assert "User promoted to admin." in result.output


def test_existing_customer_cli_promotion_with_flag(app, sample_user):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=[
            "create-admin",
            "--username", "promote_flag",
            "--name", "Promote Flag",
            "--email", sample_user.email,
            "--password", "CliPassword123",
            "--promote",
        ],
    )

    assert result.exit_code == 0
    assert "User promoted to admin." in result.output


def test_existing_admin_cli(app, sample_admin):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=[
            "create-admin",
            "--username", "existing_admin",
            "--name", "Existing Admin",
            "--email", sample_admin.email,
            "--password", "CliPassword123",
        ],
    )

    assert result.exit_code == 0
    assert "The existing user is already an admin." in result.output


def test_new_admin_cli_taken_username(app, sample_user):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=[
            "create-admin",
            "--username", sample_user.username,
            "--name", "Taken Username",
            "--email", "taken_username@test.local",
            "--password", "CliPassword123",
        ],
    )

    assert result.exit_code == 1
    assert "username is already registered." in result.output


def test_admin_cli_invalid_email_and_short_password(app):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=[
            "create-admin",
            "--username", "invalid_cli",
            "--name", "Invalid CLI",
            "--email", "bad",
            "--password", "12345",
        ],
    )

    assert result.exit_code == 2
    assert "email must be a valid email address." in result.output
    assert "password must be at least 6 characters." in result.output
