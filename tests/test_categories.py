import uuid

from app import db
from models import Category, Product


def test_get_categories_empty(client):
    response = client.get("/categories")

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 0
    assert body["categories"] == []


def test_get_categories_returns_created(client):
    db.session.add_all([
        Category(name="Books", slug="books", is_active=True),
        Category(name="Electronics", slug="electronics", is_active=True),
    ])
    db.session.commit()

    response = client.get("/categories")

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 2
    assert len(body["categories"]) == 2


def test_get_category_by_id_success(client, sample_category):
    response = client.get(f"/categories/{sample_category.id}")

    assert response.status_code == 200
    body = response.get_json()
    assert body["name"] == "Test Category"
    assert body["products"] == []


def test_get_category_by_id_not_found(client):
    response = client.get(f"/categories/{uuid.uuid4()}")

    assert response.status_code == 404


def test_get_category_by_id_invalid_uuid(client):
    response = client.get("/categories/abc123")

    assert response.status_code == 400


def test_create_category_success(client):
    response = client.post("/categories", json={"name": "Electronics"})

    assert response.status_code == 201
    body = response.get_json()
    assert body["category"]["id"]
    assert body["category"]["slug"] == "electronics"


def test_create_category_missing_name(client):
    response = client.post("/categories", json={})

    assert response.status_code == 400


def test_create_category_duplicate_name(client):
    db.session.add(Category(name="Books", slug="books", is_active=True))
    db.session.commit()

    response = client.post("/categories", json={"name": "Books"})

    assert response.status_code == 409


def test_create_category_invalid_is_active_type(client):
    response = client.post(
        "/categories",
        json={"name": "X", "is_active": "yes"},
    )

    assert response.status_code == 400


def test_update_category_success(client, sample_category):
    response = client.put(
        f"/categories/{sample_category.id}",
        json={"is_active": False},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["is_active"] is False
    assert body["name"] == "Test Category"


def test_update_category_not_found(client):
    response = client.put(
        f"/categories/{uuid.uuid4()}",
        json={"is_active": False},
    )

    assert response.status_code == 404


def test_update_category_duplicate_name_conflict(client):
    category_a = Category(name="A", slug="a", is_active=True)
    category_b = Category(name="B", slug="b", is_active=True)
    db.session.add_all([category_a, category_b])
    db.session.commit()

    response = client.put(
        f"/categories/{category_b.id}",
        json={"name": "A"},
    )

    assert response.status_code == 409


def test_update_category_invalid_is_active_type(client, sample_category):
    response = client.put(
        f"/categories/{sample_category.id}",
        json={"is_active": "false"},
    )

    assert response.status_code == 400


def test_delete_category_success(client, sample_category):
    response = client.delete(f"/categories/{sample_category.id}")

    assert response.status_code == 200
    assert response.get_json()["message"] == "Category deleted successfully."


def test_delete_category_not_found(client):
    response = client.delete(f"/categories/{uuid.uuid4()}")

    assert response.status_code == 404


def test_delete_category_blocked_by_products(client):
    category = Category(name="Products Category", slug="products-category", is_active=True)
    db.session.add(category)
    db.session.commit()
    product = Product(
        category_id=category.id,
        name="Test Product",
        price=10,
        stock=1,
    )
    db.session.add(product)
    db.session.commit()

    response = client.delete(f"/categories/{category.id}")

    assert response.status_code == 400
    assert "1 product(s)" in response.get_json()["error"]
