import re
import uuid
from decimal import Decimal, InvalidOperation
from flask import request, jsonify
from sqlalchemy.exc import IntegrityError
from app import app, db
from models import User, Category, Product, Order, OrderItem
from models.user import VALID_ROLES


def parse_uuid(value):
    if value is None:
        return None
    try:
        return uuid.UUID(str(value).strip())
    except (ValueError, TypeError, AttributeError):
        return None


def parse_decimal(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError, AttributeError):
        return None


def get_json_dict():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def make_slug(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return cleaned or "category"


@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok", "message": "RevoShop API Checkpoint 2"}), 200


# ---------------- USER REGISTER & GET ----------------
@app.route("/register", methods=["POST"])
def register():
    data = get_json_dict()
    if data is None:
        return jsonify({"error": "request body harus berupa JSON object"}), 400

    raw_name = data.get("name")
    raw_email = data.get("email")
    raw_password = data.get("password")
    raw_role = data.get("role")

    name = raw_name.strip() if isinstance(raw_name, str) else ""
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""
    role = raw_role.strip().lower() if isinstance(raw_role, str) and raw_role.strip() else "customer"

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
    results = []
    for u in users:
        user_dict = u.to_dict()
        user_dict["orders_count"] = len(u.orders) if u.orders is not None else 0
        results.append(user_dict)
    return jsonify({"count": len(results), "users": results}), 200


# ---------------- CATEGORIES GET & POST ----------------
@app.route("/categories", methods=["GET"])
def get_categories():
    categories = Category.query.order_by(Category.name.asc()).all()
    results = []
    for c in categories:
        cat_dict = c.to_dict()
        cat_dict["products_count"] = len(c.products) if c.products is not None else 0
        results.append(cat_dict)
    return jsonify({"count": len(results), "categories": results}), 200


@app.route("/categories", methods=["POST"])
def create_category():
    data = get_json_dict()
    if data is None:
        return jsonify({"error": "request body harus berupa JSON object"}), 400

    raw_name = data.get("name")
    raw_slug = data.get("slug")
    raw_is_active = data.get("is_active")

    name = raw_name.strip() if isinstance(raw_name, str) else ""
    if not name:
        return jsonify({"error": "name kategori wajib diisi"}), 400

    if isinstance(raw_slug, str) and raw_slug.strip():
        slug = make_slug(raw_slug)
    else:
        slug = make_slug(name)

    if raw_is_active is None:
        is_active = True
    elif isinstance(raw_is_active, bool):
        is_active = raw_is_active
    else:
        return jsonify({"error": "is_active harus berupa boolean (true/false)"}), 400

    if Category.query.filter_by(name=name).first():
        return jsonify({"error": "nama kategori sudah ada"}), 409

    category = Category(name=name, slug=slug, is_active=is_active)

    try:
        db.session.add(category)
        db.session.commit()
        db.session.refresh(category)
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal membuat kategori"}), 409

    return jsonify({"message": "kategori berhasil dibuat", "category": category.to_dict()}), 201


# ---------------- PRODUCTS GET & POST ----------------
@app.route("/products", methods=["GET"])
def get_products():
    query = Product.query

    category_id = request.args.get("category_id")
    if category_id is not None and category_id != "":
        cid = parse_uuid(category_id)
        if not cid:
            return jsonify({"error": "format category_id tidak valid"}), 400
        query = query.filter(Product.category_id == cid)

    products = query.order_by(Product.name.asc()).all()
    results = []
    for p in products:
        prod_dict = p.to_dict()
        prod_dict["category"] = p.category.to_dict() if p.category else None
        results.append(prod_dict)

    return jsonify({"count": len(results), "products": results}), 200


@app.route("/products", methods=["POST"])
def create_product():
    data = get_json_dict()
    if data is None:
        return jsonify({"error": "request body harus berupa JSON object"}), 400

    raw_name = data.get("name")
    category_id = data.get("category_id")
    price_raw = data.get("price")
    stock_raw = data.get("stock")

    name = raw_name.strip() if isinstance(raw_name, str) else ""
    if not name or category_id is None or price_raw is None:
        return jsonify({"error": "category_id, name, dan price wajib diisi"}), 400

    cid = parse_uuid(category_id)
    if not cid:
        return jsonify({"error": "format category_id tidak valid"}), 400

    category = db.session.get(Category, cid)
    if not category:
        return jsonify({"error": "category_id tidak ditemukan"}), 404
    if category.is_active is False:
        return jsonify({"error": f"kategori '{category.name}' sedang tidak aktif"}), 400

    price = parse_decimal(price_raw)
    if price is None or price < 0:
        return jsonify({"error": "price harus berupa angka >= 0"}), 400

    if stock_raw is None:
        stock = 0
    elif isinstance(stock_raw, bool):
        return jsonify({"error": "stock harus berupa bilangan bulat"}), 400
    else:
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
        db.session.refresh(product)
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal menyimpan produk"}), 400

    payload = product.to_dict()
    payload["category"] = product.category.to_dict() if product.category else None
    return jsonify({"message": "produk berhasil dibuat", "product": payload}), 201


# ---------------- ORDERS GET & POST ----------------
@app.route("/orders", methods=["GET"])
def get_orders():
    orders = Order.query.order_by(Order.order_date.desc()).all()
    results = []
    for o in orders:
        order_dict = o.to_dict()
        order_dict["user"] = (
            {"id": str(o.user.id), "name": o.user.name, "email": o.user.email}
            if o.user
            else None
        )
        items_list = []
        for oi in (o.items or []):
            oi_dict = oi.to_dict()
            oi_dict["product"] = (
                {"id": str(oi.product.id), "name": oi.product.name}
                if oi.product
                else None
            )
            items_list.append(oi_dict)
        order_dict["items"] = items_list
        results.append(order_dict)

    return jsonify({"count": len(results), "orders": results}), 200


@app.route("/orders", methods=["POST"])
def create_order():
    data = get_json_dict()
    if data is None:
        return jsonify({"error": "request body harus berupa JSON object"}), 400

    uid = parse_uuid(data.get("user_id"))
    items_payload = data.get("items")

    if not uid:
        return jsonify({"error": "user_id wajib diisi dengan format UUID valid"}), 400

    user = db.session.get(User, uid)
    if not user:
        return jsonify({"error": "user tidak ditemukan"}), 404

    if not isinstance(items_payload, list) or len(items_payload) == 0:
        return jsonify({"error": "items wajib berupa list dan minimal 1 item"}), 400

    total_amount = Decimal("0.00")
    order_items = []

    for entry in items_payload:
        if not isinstance(entry, dict):
            return jsonify({"error": "setiap item pada items harus berupa JSON object"}), 400

        pid = parse_uuid(entry.get("product_id"))
        if not pid:
            return jsonify({"error": "format product_id tidak valid"}), 400

        raw_qty = entry.get("quantity")
        if raw_qty is None or isinstance(raw_qty, bool):
            return jsonify({"error": "quantity wajib diisi berupa bilangan bulat"}), 400

        try:
            qty = int(raw_qty)
        except (ValueError, TypeError):
            return jsonify({"error": "quantity harus berupa bilangan bulat"}), 400

        if qty <= 0:
            return jsonify({"error": "quantity harus > 0"}), 400

        product = db.session.get(Product, pid)
        if not product:
            return jsonify({"error": f"produk {pid} tidak ditemukan"}), 404

        if product.category and product.category.is_active is False:
            return jsonify({
                "error": f"produk '{product.name}' tidak dapat dipesan karena kategorinya tidak aktif"
            }), 409

        if product.stock is None or product.stock < qty:
            return jsonify({"error": f"stok produk '{product.name}' tidak mencukupi"}), 409

        if product.price is None:
            return jsonify({"error": f"harga produk '{product.name}' belum diatur"}), 400

        unit_price = Decimal(str(product.price))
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
    payload["user"] = (
        {"id": str(order.user.id), "name": order.user.name, "email": order.user.email}
        if order.user
        else None
    )
    payload["items"] = [
        {
            **oi.to_dict(),
            "product_name": oi.product.name if oi.product else None,
        }
        for oi in (order.items or [])
    ]
    return jsonify({"message": "order berhasil dibuat", "order": payload}), 201