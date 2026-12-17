from decimal import Decimal
from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import User, Product, Order, OrderItem
from routes.helpers import get_json_dict, parse_uuid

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
        return jsonify({"error": "request body harus berupa JSON object"}), 400

    uid = parse_uuid(data.get("user_id"))
    items_payload = data.get("items")

    if uid is None:
        return jsonify({"error": "user_id wajib diisi dengan format UUID valid"}), 400

    if not isinstance(items_payload, list) or len(items_payload) == 0:
        return jsonify({"error": "items wajib berupa list dan minimal 1 item"}), 400

    user = db.session.get(User, uid)
    if user is None:
        return jsonify({"error": "user tidak ditemukan"}), 404

    # cek duplikasi product_id lebih dulu, sebelum proses stok
    seen_product_ids = set()
    for entry in items_payload:
        if isinstance(entry, dict):
            pid_check = parse_uuid(entry.get("product_id"))
            if pid_check is not None:
                if pid_check in seen_product_ids:
                    return jsonify({
                        "error": "product_id tidak boleh duplikat dalam satu order; gabungkan quantity-nya menjadi satu item"
                    }), 400
                seen_product_ids.add(pid_check)

    total_amount = Decimal("0.00")
    order_items = []
    products_to_decrement = []

    for entry in items_payload:
        if not isinstance(entry, dict):
            return jsonify({"error": "setiap item pada items harus berupa JSON object"}), 400

        pid = parse_uuid(entry.get("product_id"))
        if pid is None:
            return jsonify({"error": "format product_id tidak valid"}), 400

        raw_qty = entry.get("quantity")
        if isinstance(raw_qty, bool) or not isinstance(raw_qty, int):
            return jsonify({"error": "quantity harus berupa bilangan bulat (integer), bukan desimal/boolean"}), 400

        qty = raw_qty
        if qty <= 0:
            return jsonify({"error": "quantity harus > 0"}), 400


        product = db.session.get(Product, pid)
        if product is None:
            return jsonify({"error": f"produk {pid} tidak ditemukan"}), 404

        if product.category is not None and product.category.is_active is False:
            return jsonify({
                "error": f"produk '{product.name}' tidak dapat dipesan karena kategorinya tidak aktif"
            }), 409

        if product.stock is None or product.stock < qty:
            return jsonify({"error": f"stok produk '{product.name}' tidak mencukupi"}), 409

        if product.price is None:
            return jsonify({"error": f"harga produk '{product.name}' belum diatur"}), 400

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
        return jsonify({"error": "gagal membuat order"}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while creating order")
        return jsonify({"error": "gagal membuat order"}), 500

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
    return jsonify({"message": "order berhasil dibuat", "order": payload}), 201