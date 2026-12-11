import uuid
from decimal import Decimal, InvalidOperation
from flask import request, jsonify
from sqlalchemy.exc import IntegrityError
from app import app, db
from models import User, Category, Product, Order, OrderItem
from models.user import VALID_ROLES


def parse_uuid(value: str):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        return None


def parse_decimal(value):
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok", "message": "RevoShop API Checkpoint 2"}), 200


# ---------------- USER REGISTER & GET ----------------
@app.route("/register", methods=["POST"])
@app.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = (data.get("role") or "customer").strip().lower()

    if not name or not email or not password:
        return jsonify({"error": "name, email, dan password wajib diisi"}), 400

    if len(password) < 6:
        return jsonify({"error": "password minimal 6 karakter"}), 400

    if role not in VALID_ROLES:
        return jsonify({"error": f"role tidak valid; pilihan: {sorted(VALID_ROLES)}"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email sudah terdaftar"}), 409

    user = User(name=name, email=email, role=role)
    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal mendaftarkan user"}), 409

    return jsonify({"message": "registrasi berhasil", "user": user.to_dict()}), 201


@app.route("/users", methods=["GET"])
def get_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"count": len(users), "users": [u.to_dict() for u in users]}), 200


# ---------------- CATEGORIES GET & POST ----------------
@app.route("/categories", methods=["GET"])
def get_categories():
    categories = Category.query.order_by(Category.name.asc()).all()
    return jsonify({
        "count": len(categories),
        "categories": [c.to_dict() for c in categories],
    }), 200


@app.route("/categories", methods=["POST"])
def create_category():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    slug = (data.get("slug") or "").strip().lower() or name.lower().replace(" ", "-")
    is_active = bool(data.get("is_active", True))

    if not name:
        return jsonify({"error": "name kategori wajib diisi"}), 400

    if Category.query.filter_by(name=name).first():
        return jsonify({"error": "nama kategori sudah ada"}), 409

    category = Category(name=name, slug=slug, is_active=is_active)

    try:
        db.session.add(category)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal membuat kategori"}), 409

    return jsonify({"message": "kategori berhasil dibuat", "category": category.to_dict()}), 201


# ---------------- PRODUCTS GET & POST ----------------
@app.route("/products", methods=["GET"])
def get_products():
    products = Product.query.order_by(Product.name.asc()).all()
    return jsonify({
        "count": len(products),
        "products": [p.to_dict() for p in products],
    }), 200


@app.route("/products", methods=["POST"])
def create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    category_id = data.get("category_id")
    price_raw = data.get("price")
    stock_raw = data.get("stock", 0)

    if not name or not category_id or price_raw is None:
        return jsonify({"error": "category_id, name, dan price wajib diisi"}), 400

    cid = parse_uuid(category_id)
    if not cid:
        return jsonify({"error": "format category_id tidak valid"}), 400

    if not db.session.get(Category, cid):
        return jsonify({"error": "category_id tidak ditemukan"}), 404

    price = parse_decimal(price_raw)
    if price is None or price < 0:
        return jsonify({"error": "price harus berupa angka >= 0"}), 400

    try:
        stock = int(stock_raw)
    except (ValueError, TypeError):
        return jsonify({"error": "stock harus berupa bilangan bulat"}), 400

    if stock < 0:
        return jsonify({"error": "stock tidak boleh negatif"}), 400

    if Product.query.filter_by(name=name).first():
        return jsonify({"error": "nama produk sudah terdaftar"}), 409

    product = Product(category_id=cid, name=name, price=price, stock=stock)

    try:
        db.session.add(product)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal menyimpan produk"}), 400

    return jsonify({"message": "produk berhasil dibuat", "product": product.to_dict()}), 201


# ---------------- ORDERS GET & POST ----------------
@app.route("/orders", methods=["GET"])
def get_orders():
    orders = Order.query.order_by(Order.order_date.desc()).all()
    result = []
    for o in orders:
        item_dict = o.to_dict()
        item_dict["items"] = [oi.to_dict() for oi in o.items]
        result.append(item_dict)
    return jsonify({"count": len(result), "orders": result}), 200


@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}
    uid = parse_uuid(data.get("user_id"))
    items_payload = data.get("items")

    if not uid:
        return jsonify({"error": "user_id wajib diisi dengan format UUID valid"}), 400

    if not db.session.get(User, uid):
        return jsonify({"error": "user tidak ditemukan"}), 404

    if not isinstance(items_payload, list) or len(items_payload) == 0:
        return jsonify({"error": "items wajib berupa list dan minimal 1 item"}), 400

    total_amount = Decimal("0.00")
    order_items = []

    for entry in items_payload:
        pid = parse_uuid(entry.get("product_id"))
        if not pid:
            return jsonify({"error": "format product_id tidak valid"}), 400

        try:
            qty = int(entry.get("quantity", 0))
        except (ValueError, TypeError):
            return jsonify({"error": "quantity harus berupa bilangan bulat"}), 400

        if qty <= 0:
            return jsonify({"error": "quantity harus > 0"}), 400

        product = db.session.get(Product, pid)
        if not product:
            return jsonify({"error": f"produk {pid} tidak ditemukan"}), 404

        if product.stock < qty:
            return jsonify({"error": f"stok produk '{product.name}' tidak mencukupi"}), 409

        unit_price = Decimal(product.price)
        total_amount += unit_price * qty
        product.stock -= qty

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
        return jsonify({"error": "gagal membuat order"}), 400

    payload = order.to_dict()
    payload["items"] = [oi.to_dict() for oi in order.items]
    return jsonify({"message": "order berhasil dibuat", "order": payload}), 201