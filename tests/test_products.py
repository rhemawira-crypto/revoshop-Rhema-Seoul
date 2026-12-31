import uuid
from decimal import Decimal

from app import db
from models import Category, Order, OrderItem, Product, User


def test_get_products_empty(client, auth_headers):
    response = client.get("/products", headers=auth_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 0
    assert body["products"] == []


def test_get_products_returns_created(client, sample_product, auth_headers):
    response = client.get("/products", headers=auth_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 1
    assert body["products"][0]["name"] == "Test Product"


def test_get_product_by_id_success(client, sample_product, auth_headers):
    response = client.get(f"/products/{sample_product.id}", headers=auth_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["category"] is not None
    assert body["category"]["name"] == "Test Category"


def test_get_product_by_id_not_found(client, auth_headers):
    response = client.get(f"/products/{uuid.uuid4()}", headers=auth_headers)

    assert response.status_code == 404


def test_get_product_by_id_invalid_uuid(client, auth_headers):
    response = client.get("/products/abc123", headers=auth_headers)

    assert response.status_code == 400


def test_create_product_success(client, sample_category, admin_headers):
    response = client.post("/products", json={
        "name": "New Product",
        "category_id": str(sample_category.id),
        "price": 15000,
        "stock": 5,
    }, headers=admin_headers)

    assert response.status_code == 201
    body = response.get_json()
    assert body["product"]["name"] == "New Product"
    assert body["product"]["category"]["id"] == str(sample_category.id)


def test_create_product_missing_name(client, sample_category, admin_headers):
    response = client.post("/products", json={
        "category_id": str(sample_category.id),
        "price": 15000,
        "stock": 5,
    }, headers=admin_headers)

    assert response.status_code == 400


def test_create_product_name_too_long(client, sample_category, admin_headers):
    response = client.post("/products", json={
        "name": "A" * 121,
        "category_id": str(sample_category.id),
        "price": 15000,
        "stock": 5,
    }, headers=admin_headers)

    assert response.status_code == 400


def test_create_product_category_not_found(client, admin_headers):
    response = client.post("/products", json={
        "name": "New Product",
        "category_id": str(uuid.uuid4()),
        "price": 15000,
        "stock": 5,
    }, headers=admin_headers)

    assert response.status_code == 404


def test_create_product_category_inactive(client, admin_headers):
    category = Category(name="Inactive Category", is_active=False)
    db.session.add(category)
    db.session.commit()

    response = client.post("/products", json={
        "name": "New Product",
        "category_id": str(category.id),
        "price": 15000,
        "stock": 5,
    }, headers=admin_headers)

    assert response.status_code == 400


def test_create_product_price_negative(client, sample_category, admin_headers):
    response = client.post("/products", json={
        "name": "New Product",
        "category_id": str(sample_category.id),
        "price": -10,
        "stock": 5,
    }, headers=admin_headers)

    assert response.status_code == 400


def test_create_product_price_not_finite(client, sample_category, admin_headers):
    response = client.post("/products", json={
        "name": "New Product",
        "category_id": str(sample_category.id),
        "price": "NaN",
        "stock": 5,
    }, headers=admin_headers)

    assert response.status_code == 400


def test_create_product_stock_negative(client, sample_category, admin_headers):
    response = client.post("/products", json={
        "name": "New Product",
        "category_id": str(sample_category.id),
        "price": 15000,
        "stock": -5,
    }, headers=admin_headers)

    assert response.status_code == 400


def test_create_product_duplicate_name(client, sample_product, sample_category, admin_headers):
    response = client.post("/products", json={
        "name": sample_product.name,
        "category_id": str(sample_category.id),
        "price": 15000,
        "stock": 5,
    }, headers=admin_headers)

    assert response.status_code == 409


def test_update_product_partial_success(client, sample_product, admin_headers):
    original_name = sample_product.name
    original_price = sample_product.price

    response = client.put(
        f"/products/{sample_product.id}",
        json={"stock": 99},
        headers=admin_headers,
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["stock"] == 99
    assert body["name"] == original_name
    assert Decimal(str(body["price"])) == original_price


def test_update_product_not_found(client, admin_headers):
    response = client.put(
        f"/products/{uuid.uuid4()}",
        json={"stock": 99},
        headers=admin_headers,
    )

    assert response.status_code == 404


def test_update_product_category_inactive(client, sample_product, admin_headers):
    category = Category(name="Inactive Category", is_active=False)
    db.session.add(category)
    db.session.commit()

    response = client.put(
        f"/products/{sample_product.id}",
        json={"category_id": str(category.id)},
        headers=admin_headers,
    )

    assert response.status_code == 400


def test_update_product_duplicate_name_conflict(client, sample_category, admin_headers):
    product_a = Product(
        name="A",
        category_id=sample_category.id,
        price=Decimal("100"),
        stock=1,
    )
    product_b = Product(
        name="B",
        category_id=sample_category.id,
        price=Decimal("200"),
        stock=1,
    )
    db.session.add_all([product_a, product_b])
    db.session.commit()

    response = client.put(
        f"/products/{product_b.id}",
        json={"name": "A"},
        headers=admin_headers,
    )

    assert response.status_code == 409


def test_delete_product_success_no_orders(client, sample_product, admin_headers):
    response = client.delete(f"/products/{sample_product.id}", headers=admin_headers)

    assert response.status_code == 200


def test_delete_product_not_found(client, admin_headers):
    response = client.delete(f"/products/{uuid.uuid4()}", headers=admin_headers)

    assert response.status_code == 404


def test_delete_product_blocked_by_active_order(client, sample_product, admin_headers):
    user = User(
        username="orderuser",
        name="Order User",
        email="order@example.com",
        role="customer",
    )
    user.set_password("Password123")
    db.session.add(user)
    db.session.flush()

    order = Order(
        user_id=user.id,
        total_amount=Decimal("50000"),
        status="pending",
    )
    db.session.add(order)
    db.session.flush()

    db.session.add(OrderItem(
        order_id=order.id,
        product_id=sample_product.id,
        quantity=1,
        unit_price=Decimal("50000"),
    ))
    db.session.commit()

    response = client.delete(f"/products/{sample_product.id}", headers=admin_headers)

    assert response.status_code == 409
    assert "referenced by" in response.get_json()["error"]


def test_delete_product_blocked_by_delivered_order(client, sample_product, admin_headers):
    user = User(
        username="delivereduser",
        name="Delivered User",
        email="delivered@example.com",
        role="customer",
    )
    user.set_password("Password123")
    db.session.add(user)
    db.session.flush()

    order = Order(
        user_id=user.id,
        total_amount=Decimal("50000"),
        status="delivered",
    )
    db.session.add(order)
    db.session.flush()

    db.session.add(OrderItem(
        order_id=order.id,
        product_id=sample_product.id,
        quantity=1,
        unit_price=Decimal("50000"),
    ))
    db.session.commit()

    response = client.delete(f"/products/{sample_product.id}", headers=admin_headers)

    assert response.status_code == 409
    assert "referenced by" in response.get_json()["error"]


def test_delete_product_forbidden_for_customer(client, sample_product, auth_headers):
    response = client.delete(
        f"/products/{sample_product.id}",
        headers=auth_headers,
    )

    assert response.status_code == 403


def test_get_products_without_token(client):
    response = client.get("/products")

    assert response.status_code == 401
