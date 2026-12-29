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


def test_get_category_by_id_with_products(client, sample_category):
    products = [
        Product(
            category_id=sample_category.id,
            name="Product One",
            price=10,
            stock=1,
        ),
        Product(
            category_id=sample_category.id,
            name="Product Two",
            price=20,
            stock=2,
        ),
    ]
    db.session.add_all(products)
    db.session.commit()

    response = client.get(f"/categories/{sample_category.id}")

    assert response.status_code == 200
    body = response.get_json()
    assert len(body["products"]) == 2
    products_by_name = {product["name"]: product for product in body["products"]}
    assert products_by_name["Product One"]["price"] == 10.0
    assert products_by_name["Product Two"]["price"] == 20.0
    assert "name" in products_by_name["Product One"]
    assert "price" in products_by_name["Product One"]
    assert "name" in products_by_name["Product Two"]
    assert "price" in products_by_name["Product Two"]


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


def test_create_category_name_too_long(client):
    response = client.post("/categories", json={"name": "A" * 121})

    assert response.status_code == 400


def test_create_category_whitespace_only_name(client):
    response = client.post("/categories", json={"name": "   "})

    assert response.status_code == 400


def test_create_category_name_is_trimmed(client):
    response = client.post("/categories", json={"name": " Electronics "})

    assert response.status_code == 201
    assert response.get_json()["category"]["name"] == "Electronics"


def test_create_category_default_is_active_true(client):
    response = client.post("/categories", json={"name": "Electronics"})

    assert response.status_code == 201
    assert response.get_json()["category"]["is_active"] is True


def test_create_category_invalid_json_body(client):
    response = client.post("/categories", json=["not", "an", "object"])

    assert response.status_code == 400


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


def test_update_category_name_success(client, sample_category):
    response = client.put(
        f"/categories/{sample_category.id}",
        json={"name": "New Name"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["name"] == "New Name"
    assert body["slug"] == "new-name"


def test_update_category_custom_slug(client, sample_category):
    response = client.put(
        f"/categories/{sample_category.id}",
        json={"slug": "custom-slug-here"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["slug"] == "custom-slug-here"
    assert body["name"] == "Test Category"


def test_update_category_empty_body_noop(client, sample_category):
    original = {
        "name": sample_category.name,
        "slug": sample_category.slug,
        "is_active": sample_category.is_active,
    }

    response = client.put(
        f"/categories/{sample_category.id}",
        json={},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["name"] == original["name"]
    assert body["slug"] == original["slug"]
    assert body["is_active"] == original["is_active"]


def test_update_category_empty_name_rejected(client, sample_category):
    response = client.put(
        f"/categories/{sample_category.id}",
        json={"name": ""},
    )

    assert response.status_code == 400


def test_update_category_name_too_long(client, sample_category):
    response = client.put(
        f"/categories/{sample_category.id}",
        json={"name": "A" * 121},
    )

    assert response.status_code == 400


def test_update_category_invalid_json_body(client, sample_category):
    response = client.put(
        f"/categories/{sample_category.id}",
        json=["not", "an", "object"],
    )

    assert response.status_code == 400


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
