import uuid
from decimal import Decimal

from app import db
from models import Category, Order, OrderItem, Product, User


def _create_order(client, user_id=None, product_id=None, quantity=1, headers=None):
    payload = {
        "items": [{
            "product_id": str(product_id),
            "quantity": quantity,
        }],
    }
    if user_id is not None:
        payload["user_id"] = str(user_id)
    return client.post("/orders", json=payload, headers=headers)


def test_create_order_success(client, sample_user, sample_product, auth_headers, reload):
    response = _create_order(
        client,
        sample_user.id,
        sample_product.id,
        quantity=2,
        headers=auth_headers,
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["order"]["total_amount"] == 100000.0

    product = reload(Product, sample_product.id)
    assert product.stock == 10


def test_create_order_user_not_found(client, sample_product, admin_headers):
    response = _create_order(
        client,
        uuid.uuid4(),
        sample_product.id,
        headers=admin_headers,
    )

    assert response.status_code == 404


def test_create_order_product_not_found(client, sample_user, auth_headers):
    response = _create_order(
        client,
        sample_user.id,
        uuid.uuid4(),
        headers=auth_headers,
    )

    assert response.status_code == 404


def test_create_order_insufficient_stock(client, sample_user, sample_product, auth_headers):
    response = _create_order(
        client,
        sample_user.id,
        sample_product.id,
        quantity=11,
        headers=auth_headers,
    )

    assert response.status_code == 409


def test_create_order_category_inactive(client, sample_user, auth_headers):
    category = Category(
        name="Inactive Category",
        slug="inactive-category",
        is_active=False,
    )
    db.session.add(category)
    db.session.flush()

    product = Product(
        name="Inactive Category Product",
        category_id=category.id,
        price=Decimal("25000"),
        stock=10,
    )
    db.session.add(product)
    db.session.commit()

    response = _create_order(
        client,
        sample_user.id,
        product.id,
        headers=auth_headers,
    )

    assert response.status_code == 409


def test_create_order_duplicate_product_id_in_items(client, sample_user, sample_product, auth_headers):
    response = client.post("/orders", json={
        "user_id": str(sample_user.id),
        "items": [
            {"product_id": str(sample_product.id), "quantity": 1},
            {"product_id": str(sample_product.id), "quantity": 2},
        ],
    }, headers=auth_headers)

    assert response.status_code == 400


def test_create_order_quantity_not_integer(client, sample_user, sample_product, auth_headers):
    response = client.post("/orders", json={
        "user_id": str(sample_user.id),
        "items": [{
            "product_id": str(sample_product.id),
            "quantity": 1.5,
        }],
    }, headers=auth_headers)

    assert response.status_code == 400


def test_create_order_quantity_zero_or_negative(client, sample_user, sample_product, auth_headers):
    response = client.post("/orders", json={
        "user_id": str(sample_user.id),
        "items": [{
            "product_id": str(sample_product.id),
            "quantity": 0,
        }],
    }, headers=auth_headers)

    assert response.status_code == 400


def test_create_order_empty_items_array(client, sample_user, auth_headers):
    response = client.post("/orders", json={
        "user_id": str(sample_user.id),
        "items": [],
    }, headers=auth_headers)

    assert response.status_code == 400


def test_create_order_missing_user_id(client, sample_user, sample_product, auth_headers):
    response = _create_order(
        client,
        product_id=sample_product.id,
        quantity=1,
        headers=auth_headers,
    )

    assert response.status_code == 201
    assert response.get_json()["order"]["user_id"] == str(sample_user.id)


def test_get_orders_missing_user_id_param(client, sample_user, sample_product, auth_headers):
    create_response = _create_order(
        client,
        sample_user.id,
        sample_product.id,
        headers=auth_headers,
    )
    assert create_response.status_code == 201

    response = client.get("/orders", headers=auth_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 1
    assert all(order["user_id"] == str(sample_user.id) for order in body["orders"])


def test_get_orders_invalid_user_id(client, auth_headers):
    response = client.get("/orders?user_id=abc123", headers=auth_headers)

    assert response.status_code == 400


def test_get_orders_user_not_found(client, admin_headers):
    response = client.get(f"/orders?user_id={uuid.uuid4()}", headers=admin_headers)

    assert response.status_code == 404


def test_get_orders_filtered_by_user(
    client,
    sample_user,
    sample_category,
    sample_product,
    auth_headers,
):
    second_user = User(
        username="seconduser",
        name="Second User",
        email="second@example.com",
        role="customer",
    )
    second_user.set_password("Password123")
    db.session.add(second_user)
    db.session.commit()

    first_order = Order(
        user_id=sample_user.id,
        total_amount=Decimal("50000"),
        status="pending",
    )
    second_order = Order(
        user_id=second_user.id,
        total_amount=Decimal("50000"),
        status="pending",
    )
    db.session.add_all([first_order, second_order])
    db.session.flush()

    db.session.add_all([
        OrderItem(
            order_id=first_order.id,
            product_id=sample_product.id,
            quantity=1,
            unit_price=Decimal("50000"),
        ),
        OrderItem(
            order_id=second_order.id,
            product_id=sample_product.id,
            quantity=1,
            unit_price=Decimal("50000"),
        ),
    ])
    db.session.commit()

    response = client.get(f"/orders?user_id={sample_user.id}", headers=auth_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 1
    assert body["orders"][0]["user_id"] == str(sample_user.id)


def test_get_order_by_id_success(client, sample_user, sample_product, auth_headers):
    create_response = _create_order(
        client,
        sample_user.id,
        sample_product.id,
        quantity=2,
        headers=auth_headers,
    )
    assert create_response.status_code == 201
    order_id = create_response.get_json()["order"]["id"]

    response = client.get(f"/orders/{order_id}", headers=auth_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert len(body["items"]) == 1
    product = body["items"][0]["product"]
    assert product["name"] == "Test Product"
    assert product["price"] == 50000.0
    assert product["category_id"] == str(sample_product.category_id)


def test_get_order_by_id_not_found(client, auth_headers):
    response = client.get(f"/orders/{uuid.uuid4()}", headers=auth_headers)

    assert response.status_code == 404


def test_get_order_by_id_invalid_uuid(client, auth_headers):
    response = client.get("/orders/abc123", headers=auth_headers)

    assert response.status_code == 400


def test_delete_order_success(client, sample_user, sample_product, auth_headers):
    create_response = _create_order(
        client,
        sample_user.id,
        sample_product.id,
        headers=auth_headers,
    )
    assert create_response.status_code == 201
    order_id = create_response.get_json()["order"]["id"]

    response = client.delete(f"/orders/{order_id}", headers=auth_headers)

    assert response.status_code == 200
    assert db.session.query(OrderItem).filter_by(order_id=uuid.UUID(order_id)).count() == 0


def test_delete_order_not_found(client, auth_headers):
    response = client.delete(f"/orders/{uuid.uuid4()}", headers=auth_headers)

    assert response.status_code == 404


def test_update_order_status_success(client, sample_user, sample_product, admin_headers, reload):
    create_response = _create_order(
        client,
        sample_user.id,
        sample_product.id,
        quantity=3,
        headers=admin_headers,
    )
    assert create_response.status_code == 201
    order_id = create_response.get_json()["order"]["id"]

    response = client.put(
        f"/orders/{order_id}",
        json={"status": "processing"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "processing"
    product = reload(Product, sample_product.id)
    assert product.stock == 7


def test_update_order_invalid_status_value(client, sample_user, sample_product, auth_headers):
    create_response = _create_order(
        client,
        sample_user.id,
        sample_product.id,
        headers=auth_headers,
    )
    assert create_response.status_code == 201
    order_id = create_response.get_json()["order"]["id"]

    response = client.put(
        f"/orders/{order_id}",
        json={"status": "lunas"},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_update_order_missing_status_field(client, sample_user, sample_product, auth_headers):
    create_response = _create_order(
        client,
        sample_user.id,
        sample_product.id,
        headers=auth_headers,
    )
    assert create_response.status_code == 201
    order_id = create_response.get_json()["order"]["id"]

    response = client.put(
        f"/orders/{order_id}",
        json={},
        headers=auth_headers,
    )

    assert response.status_code == 400


def test_update_order_not_found(client, auth_headers):
    response = client.put(
        f"/orders/{uuid.uuid4()}",
        json={"status": "shipped"},
        headers=auth_headers,
    )

    assert response.status_code == 404
