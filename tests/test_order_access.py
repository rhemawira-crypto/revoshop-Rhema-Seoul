import uuid

import pytest

from app import db
from models import Order, Product


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_other_customer_cannot_access_owned_order(
    client,
    sample_user,
    other_user,
    other_auth_headers,
    sample_product,
    make_order,
    reload,
    method,
):
    order = make_order(sample_user, [(sample_product, 1)])

    if method == "get":
        response = client.get(
            f"/orders/{order.id}",
            headers=other_auth_headers,
        )
    elif method == "put":
        response = client.put(
            f"/orders/{order.id}",
            json={"status": "cancelled"},
            headers=other_auth_headers,
        )
    else:
        response = client.delete(
            f"/orders/{order.id}",
            headers=other_auth_headers,
        )

    assert response.status_code == 403
    assert reload(Order, order.id).status == "pending"


def test_customer_cannot_filter_other_user_orders_but_admin_can(
    client,
    sample_user,
    other_user,
    sample_product,
    auth_headers,
    admin_headers,
    make_order,
):
    make_order(other_user, [(sample_product, 1)])

    customer_response = client.get(
        f"/orders?user_id={other_user.id}",
        headers=auth_headers,
    )
    admin_response = client.get(
        f"/orders?user_id={other_user.id}",
        headers=admin_headers,
    )

    assert customer_response.status_code == 403
    assert admin_response.status_code == 200
    body = admin_response.get_json()
    assert body["count"] == 1
    assert all(order["user_id"] == str(other_user.id) for order in body["orders"])


def test_customer_can_filter_own_orders(
    client,
    sample_user,
    sample_product,
    auth_headers,
    make_order,
):
    make_order(sample_user, [(sample_product, 1)])

    response = client.get(
        f"/orders?user_id={sample_user.id}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 1
    assert all(order["user_id"] == str(sample_user.id) for order in body["orders"])


def test_customer_cannot_create_order_for_other_user(
    client,
    other_user,
    sample_product,
    auth_headers,
):
    response = client.post(
        "/orders",
        json={
            "user_id": str(other_user.id),
            "items": [{
                "product_id": str(sample_product.id),
                "quantity": 1,
            }],
        },
        headers=auth_headers,
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == (
        "You can only create orders for your own account."
    )


def test_customer_create_order_with_invalid_user_id(
    client,
    sample_product,
    auth_headers,
):
    response = client.post(
        "/orders",
        json={
            "user_id": "not-a-uuid",
            "items": [{
                "product_id": str(sample_product.id),
                "quantity": 1,
            }],
        },
        headers=auth_headers,
    )

    assert response.status_code == 400


def test_admin_create_order_for_customer(
    client,
    sample_user,
    sample_product,
    admin_headers,
):
    response = client.post(
        "/orders",
        json={
            "user_id": str(sample_user.id),
            "items": [{
                "product_id": str(sample_product.id),
                "quantity": 1,
            }],
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.get_json()["order"]["user_id"] == str(sample_user.id)


def test_admin_get_all_orders_from_both_customers(
    client,
    sample_user,
    other_user,
    sample_product,
    admin_headers,
    make_order,
):
    make_order(sample_user, [(sample_product, 1)])
    make_order(other_user, [(sample_product, 1)])

    response = client.get("/orders", headers=admin_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 2
    assert {order["user_id"] for order in body["orders"]} == {
        str(sample_user.id),
        str(other_user.id),
    }


def test_admin_get_orders_with_unknown_user_returns_not_found(
    client,
    admin_headers,
):
    response = client.get(
        f"/orders?user_id={uuid.uuid4()}",
        headers=admin_headers,
    )

    assert response.status_code == 404


def test_owner_deletes_pending_order(
    client,
    sample_user,
    sample_product,
    auth_headers,
    make_order,
    reload,
):
    order = make_order(sample_user, [(sample_product, 1)])

    response = client.delete(
        f"/orders/{order.id}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert reload(Product, sample_product.id).stock == 10
    assert reload(Order, order.id) is None


def test_owner_deletes_cancelled_order(
    client,
    sample_user,
    sample_product,
    auth_headers,
    make_order,
    reload,
):
    order = make_order(sample_user, [(sample_product, 1)], status="cancelled")

    response = client.delete(
        f"/orders/{order.id}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert reload(Order, order.id) is None


@pytest.mark.parametrize(
    ("status", "expected_error"),
    [
        ("processing", "Cancel the order before deleting it."),
        ("shipped", "Cancel the order before deleting it."),
        ("delivered", "Delivered orders cannot be deleted."),
    ],
)
def test_admin_cannot_delete_forbidden_order_status(
    client,
    sample_user,
    sample_product,
    admin_headers,
    make_order,
    reload,
    status,
    expected_error,
):
    order = make_order(sample_user, [(sample_product, 1)], status=status)

    response = client.delete(
        f"/orders/{order.id}",
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == expected_error
    assert reload(Order, order.id) is not None


def test_admin_cannot_delete_product_referenced_by_cancelled_order(
    client,
    sample_user,
    sample_product,
    admin_headers,
    make_order,
    reload,
):
    make_order(sample_user, [(sample_product, 1)], status="cancelled")

    response = client.delete(
        f"/products/{sample_product.id}",
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert "referenced by" in response.get_json()["error"]
    assert reload(Product, sample_product.id) is not None


def test_admin_can_delete_product_without_orders(
    client,
    sample_product,
    admin_headers,
    reload,
):
    response = client.delete(
        f"/products/{sample_product.id}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert reload(Product, sample_product.id) is None


def test_customer_cannot_delete_product(
    client,
    sample_product,
    auth_headers,
):
    response = client.delete(
        f"/products/{sample_product.id}",
        headers=auth_headers,
    )

    assert response.status_code == 403
