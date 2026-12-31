import pytest

from app import db
from models import Order, Product


def _create_order(client, sample_user, sample_product, quantity, headers):
    response = client.post(
        "/orders",
        json={
            "user_id": str(sample_user.id),
            "items": [{
                "product_id": str(sample_product.id),
                "quantity": quantity,
            }],
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.get_json()["order"]["id"]


def test_customer_create_order_does_not_change_stock(
    client, sample_user, sample_product, auth_headers, make_order, reload
):
    response = client.post(
        "/orders",
        json={"items": [{
            "product_id": str(sample_product.id),
            "quantity": 3,
        }]},
        headers=auth_headers,
    )

    assert response.status_code == 201
    product = reload(Product, sample_product.id)
    order_id = response.get_json()["order"]["id"]
    order = reload(Order, order_id)
    assert product.stock == 10
    assert order.status == "pending"


def test_admin_processing_deducts_and_cancelling_restores_stock(
    client, sample_user, sample_product, admin_headers, make_order, reload
):
    order = make_order(sample_user, [(sample_product, 3)])

    response = client.put(
        f"/orders/{order.id}",
        json={"status": "processing"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert reload(Product, sample_product.id).stock == 7

    response = client.put(
        f"/orders/{order.id}",
        json={"status": "cancelled"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert reload(Product, sample_product.id).stock == 10


def test_customer_pending_to_cancelled_does_not_change_stock(
    client, sample_user, sample_product, auth_headers, make_order, reload
):
    order = make_order(sample_user, [(sample_product, 3)])

    response = client.put(
        f"/orders/{order.id}",
        json={"status": "cancelled"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert reload(Product, sample_product.id).stock == 10


def test_second_pending_order_cannot_overconsume_stock(
    client, sample_user, sample_product, admin_headers, make_order, reload
):
    first = make_order(sample_user, [(sample_product, 6)])
    second = make_order(sample_user, [(sample_product, 6)])

    first_response = client.put(
        f"/orders/{first.id}",
        json={"status": "processing"},
        headers=admin_headers,
    )
    second_response = client.put(
        f"/orders/{second.id}",
        json={"status": "processing"},
        headers=admin_headers,
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 409
    assert (
        "Insufficient stock for product 'Test Product': required 6, available 4."
        in second_response.get_json()["error"]
    )
    assert reload(Product, sample_product.id).stock == 4
    assert reload(Order, second.id).status == "pending"


def test_atomic_multi_item_stock_update(
    client, sample_user, sample_product, admin_headers, make_order, make_product,
    reload
):
    second_product = make_product("P2", stock=1)
    order = make_order(
        sample_user,
        [(sample_product, 2), (second_product, 5)],
    )

    response = client.put(
        f"/orders/{order.id}",
        json={"status": "processing"},
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert "P2" in response.get_json()["error"]
    assert reload(Product, sample_product.id).stock == 10
    assert reload(Product, second_product.id).stock == 1


def test_processing_rechecks_admin_lowered_stock(
    client, sample_user, sample_product, admin_headers, make_order, reload
):
    order = make_order(sample_user, [(sample_product, 3)])
    update = client.put(
        f"/products/{sample_product.id}",
        json={"stock": 1},
        headers=admin_headers,
    )
    assert update.status_code == 200

    response = client.put(
        f"/orders/{order.id}",
        json={"status": "processing"},
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert reload(Product, sample_product.id).stock == 1
    assert reload(Order, order.id).status == "pending"


def test_happy_path_deducts_stock_once(
    client, sample_user, sample_product, admin_headers, make_order, reload
):
    order = make_order(sample_user, [(sample_product, 3)])

    for status in ("processing", "shipped", "delivered"):
        response = client.put(
            f"/orders/{order.id}",
            json={"status": status},
            headers=admin_headers,
        )
        assert response.status_code == 200

    assert reload(Product, sample_product.id).stock == 7
    assert reload(Order, order.id).status == "delivered"


@pytest.mark.parametrize(
    ("from_status", "to_status"),
    [
        ("delivered", "cancelled"),
        ("cancelled", "processing"),
        ("shipped", "cancelled"),
        ("pending", "shipped"),
        ("pending", "delivered"),
        ("pending", "pending"),
        ("processing", "processing"),
    ],
)
def test_invalid_status_transitions_do_not_change_stock(
    client,
    sample_user,
    sample_product,
    admin_headers,
    make_order,
    reload,
    from_status,
    to_status,
):
    order = make_order(
        sample_user,
        [(sample_product, 2)],
        status=from_status,
    )

    response = client.put(
        f"/orders/{order.id}",
        json={"status": to_status},
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == (
        f"Cannot change order status from '{from_status}' to '{to_status}'."
    )
    assert reload(Product, sample_product.id).stock == 10
    assert reload(Order, order.id).status == from_status


def test_customer_status_permissions(
    client, sample_user, sample_product, auth_headers, admin_headers,
    make_order, reload
):
    pending_order = make_order(sample_user, [(sample_product, 1)])
    response = client.put(
        f"/orders/{pending_order.id}",
        json={"status": "processing"},
        headers=auth_headers,
    )

    assert response.status_code == 403
    assert (
        "Only an admin can change the order status to 'processing'"
        in response.get_json()["error"]
    )
    assert reload(Product, sample_product.id).stock == 10

    processing_order = make_order(sample_user, [(sample_product, 1)])
    admin_response = client.put(
        f"/orders/{processing_order.id}",
        json={"status": "processing"},
        headers=admin_headers,
    )
    assert admin_response.status_code == 200
    assert reload(Product, sample_product.id).stock == 9

    customer_response = client.put(
        f"/orders/{processing_order.id}",
        json={"status": "cancelled"},
        headers=auth_headers,
    )
    assert customer_response.status_code == 403
    assert reload(Product, sample_product.id).stock == 9


def test_invalid_status_payloads(
    client, sample_user, sample_product, admin_headers, make_order
):
    order = make_order(sample_user, [(sample_product, 1)])

    invalid_status = client.put(
        f"/orders/{order.id}",
        json={"status": "paid"},
        headers=admin_headers,
    )
    missing_status = client.put(
        f"/orders/{order.id}",
        json={},
        headers=admin_headers,
    )
    non_json = client.put(
        f"/orders/{order.id}",
        data="status=processing",
        headers=admin_headers,
    )

    assert invalid_status.status_code == 422
    assert missing_status.status_code == 400
    assert missing_status.get_json()["error"] == "status is required."
    assert non_json.status_code == 400


def test_order_total_snapshot_survives_product_price_change(
    client, sample_user, sample_product, auth_headers, admin_headers, reload
):
    order_id = _create_order(
        client,
        sample_user,
        sample_product,
        quantity=2,
        headers=auth_headers,
    )

    update = client.put(
        f"/products/{sample_product.id}",
        json={"price": 60000},
        headers=admin_headers,
    )
    assert update.status_code == 200

    response = client.get(
        f"/orders/{order_id}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["total_amount"] == 100000.0
    assert body["items"][0]["unit_price"] == 50000.0
