from decimal import Decimal
from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import User, Product, Order, OrderItem
from routes.helpers import get_json_dict, json_error_response, parse_uuid

order_bp = Blueprint("orders", __name__, url_prefix="/orders")


@order_bp.route("", methods=["GET"])
def get_orders():
    orders = Order.query.order_by(Order.order_date.desc()).all()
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


@order_bp.route("", methods=["POST"])
def create_order():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    uid = parse_uuid(data.get("user_id"))
    items_payload = data.get("items")

    errors = []
    if uid is None:
        errors.append("user_id is required and must be a valid UUID.")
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
    products_to_decrement = []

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
        products_to_decrement.append((product, qty))

        order_items.append(
            OrderItem(product_id=pid, quantity=qty, unit_price=unit_price)
        )

    order = Order(user_id=uid, total_amount=total_amount, status="pending")
    order.items = order_items

    try:
        for product, quantity in products_to_decrement:
            product.stock -= quantity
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