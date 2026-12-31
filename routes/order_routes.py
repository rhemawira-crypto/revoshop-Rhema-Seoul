from decimal import Decimal
from flask import Blueprint, jsonify, request, g
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import User, Product, Order, OrderItem
from routes.decorators import token_required
from routes.helpers import get_json_dict, json_error_response, parse_uuid

order_bp = Blueprint("orders", __name__, url_prefix="/orders")
ORDER_STATUSES = ("pending", "processing", "shipped", "delivered", "cancelled")
STOCK_COMMITTED_STATUSES = ("processing", "shipped", "delivered")
ALLOWED_TRANSITIONS = {
    "pending": {"processing", "cancelled"},
    "processing": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}


def _can_access_order(order):
    return g.current_user.role == "admin" or order.user_id == g.current_user.id


def _deduct_stock(order):
    product_ids = sorted(item.product_id for item in order.items)
    products = db.session.execute(
        db.select(Product).where(Product.id.in_(product_ids))
        .order_by(Product.id).with_for_update()
        .execution_options(populate_existing=True)
    ).scalars().all()
    products_by_id = {product.id: product for product in products}

    errors = []
    for item in order.items:
        product = products_by_id.get(item.product_id)
        if product is None:
            errors.append(
                f"Insufficient stock for product '{item.product_id}': "
                f"required {item.quantity}, available 0."
            )
        elif product.stock is None:
            errors.append(
                f"Insufficient stock for product '{product.name}': "
                f"required {item.quantity}, available 0."
            )
        elif product.stock < item.quantity:
            errors.append(
                f"Insufficient stock for product '{product.name}': "
                f"required {item.quantity}, available {product.stock}."
            )

    if errors:
        return errors

    for item in order.items:
        products_by_id[item.product_id].stock -= item.quantity
    return []


def _restore_stock(order):
    product_ids = sorted(item.product_id for item in order.items)
    products = db.session.execute(
        db.select(Product).where(Product.id.in_(product_ids))
        .order_by(Product.id).with_for_update()
        .execution_options(populate_existing=True)
    ).scalars().all()
    products_by_id = {product.id: product for product in products}

    for item in order.items:
        product = products_by_id.get(item.product_id)
        if product is not None:
            product.stock += item.quantity


@order_bp.route("", methods=["GET"])
@token_required
def get_orders():
    user_id = request.args.get("user_id")
    if g.current_user.role == "admin":
        uid = None
        if user_id is not None:
            uid = parse_uuid(user_id)
            if uid is None:
                return jsonify({"error": "user_id must be a valid UUID."}), 400
            if db.session.get(User, uid) is None:
                return jsonify({"error": "The specified user was not found."}), 404

        query = Order.query
        if uid is not None:
            query = query.filter_by(user_id=uid)
        orders = query.order_by(Order.order_date.desc()).all()
    else:
        uid = g.current_user.id
        if user_id is not None:
            requested_uid = parse_uuid(user_id)
            if requested_uid is None:
                return jsonify({"error": "user_id must be a valid UUID."}), 400
            if requested_uid != g.current_user.id:
                return jsonify({
                    "error": "You do not have permission to access this resource."
                }), 403
        orders = (
            Order.query.filter_by(user_id=uid)
            .order_by(Order.order_date.desc())
            .all()
        )
    results = []
    for o in orders:
        order_dict = o.to_dict()
        order_dict["user"] = (
            {"id": str(o.user.id), "name": o.user.name, "email": o.user.email}
            if o.user is not None
            else None
        )
        items_list = []
        for oi in (o.items or []):
            oi_dict = oi.to_dict()
            oi_dict["product"] = (
                {"id": str(oi.product.id), "name": oi.product.name}
                if oi.product is not None
                else None
            )
            items_list.append(oi_dict)
        order_dict["items"] = items_list
        results.append(order_dict)

    return jsonify({"count": len(results), "orders": results}), 200


@order_bp.route("/<order_id>", methods=["GET"])
@token_required
def get_order_by_id(order_id):
    oid = parse_uuid(order_id)
    if oid is None:
        return jsonify({"error": "The order ID must be a valid UUID."}), 400

    order = db.session.get(Order, oid)
    if order is None:
        return jsonify({"error": "The requested order was not found."}), 404
    if not _can_access_order(order):
        return jsonify({
            "error": "You do not have permission to access this resource."
        }), 403

    payload = order.to_dict()
    payload["user"] = (
        {"id": str(order.user.id), "name": order.user.name, "email": order.user.email}
        if order.user is not None
        else None
    )
    items_list = []
    for item in (order.items or []):
        item_dict = item.to_dict()
        if item.product is None:
            item_dict["product"] = None
        else:
            product_dict = item.product.to_dict()
            item_dict["product"] = {
                "id": product_dict["id"],
                "name": product_dict["name"],
                "price": product_dict["price"],
                "category_id": product_dict["category_id"],
            }
        items_list.append(item_dict)
    payload["items"] = items_list
    return jsonify(payload), 200


@order_bp.route("", methods=["POST"])
@token_required
def create_order():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    items_payload = data.get("items")

    errors = []
    if "user_id" in data:
        uid = parse_uuid(data.get("user_id"))
        if uid is None:
            errors.append("user_id is required and must be a valid UUID.")
        elif g.current_user.role != "admin" and uid != g.current_user.id:
            return jsonify({
                "error": "You can only create orders for your own account."
            }), 403
    else:
        uid = g.current_user.id

    if not isinstance(items_payload, list) or len(items_payload) == 0:
        errors.append("items must be a non-empty array.")

    seen_product_ids = set()
    validated_items = []
    if isinstance(items_payload, list):
        for index, entry in enumerate(items_payload):
            if not isinstance(entry, dict):
                errors.append(f"items[{index}] must be a JSON object.")
                continue

            item_is_valid = True
            pid = parse_uuid(entry.get("product_id"))
            if pid is None:
                errors.append(f"items[{index}].product_id must be a valid UUID.")
                item_is_valid = False
            elif pid in seen_product_ids:
                errors.append(f"items[{index}].product_id duplicates another item.")
                item_is_valid = False
            else:
                seen_product_ids.add(pid)

            raw_qty = entry.get("quantity")
            if isinstance(raw_qty, bool) or not isinstance(raw_qty, int):
                errors.append(f"items[{index}].quantity must be an integer.")
                item_is_valid = False
            elif raw_qty <= 0:
                errors.append(f"items[{index}].quantity must be greater than 0.")
                item_is_valid = False

            if item_is_valid:
                validated_items.append((index, pid, raw_qty))

    if errors:
        return json_error_response(errors)

    user = db.session.get(User, uid)
    if user is None:
        return jsonify({"error": "The specified user was not found."}), 404

    total_amount = Decimal("0.00")
    order_items = []
    for index, pid, qty in validated_items:

        product = db.session.get(Product, pid)
        if product is None:
            return jsonify({"error": f"items[{index}].product_id references an unknown product."}), 404

        if product.category is not None and product.category.is_active is False:
            return jsonify({
                "error": f"items[{index}]: product '{product.name}' cannot be ordered because its category is inactive."
            }), 409

        if product.stock is None:
            return jsonify({
                "error": f"Stock is not configured for product '{product.name}'."
            }), 409
        if product.stock < qty:
            return jsonify({
                "error": f"Insufficient stock for product '{product.name}': requested {qty}, available {product.stock}."
            }), 409

        if product.price is None:
            return jsonify({"error": f"Product '{product.name}' does not have a price configured."}), 400

        unit_price = Decimal(str(product.price))
        total_amount += unit_price * qty
        order_items.append(
            OrderItem(product_id=pid, quantity=qty, unit_price=unit_price)
        )

    order = Order(user_id=uid, total_amount=total_amount, status="pending")
    order.items = order_items

    try:
        db.session.add(order)
        db.session.commit()
        db.session.refresh(order)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while creating order")
        return jsonify({"error": "Could not create order because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while creating order")
        return jsonify({"error": "Could not create order due to a database error."}), 500

    payload = order.to_dict()
    payload["user"] = (
        {"id": str(order.user.id), "name": order.user.name, "email": order.user.email}
        if order.user is not None
        else None
    )
    payload["items"] = [
        {
            **oi.to_dict(),
            "product_name": (
                oi.product.name if oi.product is not None else None
            ),
        }
        for oi in (order.items or [])
    ]
    return jsonify({"message": "Order created successfully.", "order": payload}), 201


@order_bp.route("/<order_id>", methods=["DELETE"])
@token_required
def delete_order(order_id):
    oid = parse_uuid(order_id)
    if oid is None:
        return jsonify({"error": "The order ID must be a valid UUID."}), 400

    order = db.session.execute(
        db.select(Order).where(Order.id == oid)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if order is None:
        return jsonify({"error": "The requested order was not found."}), 404
    if not _can_access_order(order):
        return jsonify({
            "error": "You do not have permission to access this resource."
        }), 403
    if order.status == "delivered":
        return jsonify({"error": "Delivered orders cannot be deleted."}), 409
    if order.status in ("processing", "shipped"):
        return jsonify({"error": "Cancel the order before deleting it."}), 409

    try:
        db.session.delete(order)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while deleting order")
        return jsonify({"error": "Could not delete order because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while deleting order")
        return jsonify({"error": "Could not delete order due to a database error."}), 500

    return jsonify({"message": "Order deleted successfully."}), 200


@order_bp.route("/<order_id>", methods=["PUT"])
@token_required
def update_order(order_id):
    oid = parse_uuid(order_id)
    if oid is None:
        return jsonify({"error": "The order ID must be a valid UUID."}), 400

    order = db.session.execute(
        db.select(Order).where(Order.id == oid)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if order is None:
        return jsonify({"error": "The requested order was not found."}), 404
    if not _can_access_order(order):
        return jsonify({
            "error": "You do not have permission to access this resource."
        }), 403

    data = get_json_dict()
    if data is None or "status" not in data:
        return jsonify({"error": "status is required."}), 400

    status = data["status"]
    if status not in ORDER_STATUSES:
        return jsonify({
            "error": (
                "status must be one of: pending, processing, shipped, "
                "delivered, cancelled."
            )
        }), 422

    if status not in ALLOWED_TRANSITIONS[order.status]:
        return jsonify({
            "error": (
                f"Cannot change order status from '{order.status}' to '{status}'."
            )
        }), 409

    if (
        g.current_user.role != "admin"
        and not (order.status == "pending" and status == "cancelled")
    ):
        return jsonify({
            "error": f"Only an admin can change the order status to '{status}'."
        }), 403

    if order.status == "pending" and status == "processing":
        stock_errors = _deduct_stock(order)
        if stock_errors:
            db.session.rollback()
            return json_error_response(stock_errors, 409)
    elif order.status == "processing" and status == "cancelled":
        _restore_stock(order)

    order.status = status

    try:
        db.session.commit()
        db.session.refresh(order)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while updating order")
        return jsonify({"error": "Could not update order because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while updating order")
        return jsonify({"error": "Could not update order due to a database error."}), 500

    return jsonify(order.to_dict()), 200