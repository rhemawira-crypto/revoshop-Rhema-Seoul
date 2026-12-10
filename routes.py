import uuid
from decimal import Decimal, InvalidOperation
from flask import request, jsonify
from sqlalchemy.exc import IntegrityError
from app import app, db
from models import User, Category, Product, Order, OrderItem, utc_now

VALID_ORDER_STATUSES = {"pending", "processing", "shipped", "delivered", "cancelled"}


# =====================================================================
# HELPER VALIDASI & SERIALISASI
# =====================================================================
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


def serialize_order(order: Order) -> dict:
    data = order.to_dict()
    data["user"] = (
        {"id": str(order.user.id), "name": order.user.name, "email": order.user.email}
        if order.user
        else None
    )
    data["items"] = []
    for item in order.items:
        item_dict = item.to_dict()
        item_dict["product_name"] = item.product.name if item.product else None
        item_dict["subtotal"] = float(item.unit_price * item.quantity)
        data["items"].append(item_dict)
    return data


# =====================================================================
# HEALTH CHECK
# =====================================================================
@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "service": "revoshop-api"}), 200


# =====================================================================
# 1. USERS (REGISTER, LOGIN, GET, PUT, DELETE)
# =====================================================================
@app.route("/register", methods=["POST"])
def register_user():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        return jsonify({"error": "name, email, dan password wajib diisi"}), 400

    if len(password) < 6:
        return jsonify({"error": "password minimal 6 karakter"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email sudah terdaftar"}), 409

    user = User(name=name, email=email)
    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal mendaftarkan user karena konflik data"}), 409

    return jsonify({"message": "registrasi berhasil", "user": user.to_dict()}), 201


@app.route("/login", methods=["POST"])
def login_user():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "email dan password wajib diisi"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "email atau password salah"}), 401

    return jsonify({"message": "login berhasil", "user": user.to_dict()}), 200


@app.route("/users", methods=["GET"])
def get_users():
    search = (request.args.get("q") or "").strip()
    query = User.query
    if search:
        pattern = f"%{search}%"
        query = query.filter(db.or_(User.name.ilike(pattern), User.email.ilike(pattern)))

    users = query.order_by(User.created_at.desc()).all()
    return jsonify({"count": len(users), "users": [u.to_dict() for u in users]}), 200


@app.route("/users/<user_id>", methods=["GET"])
def get_user_detail(user_id):
    uid = parse_uuid(user_id)
    if not uid:
        return jsonify({"error": "format user_id tidak valid (harus UUID)"}), 400

    user = db.session.get(User, uid)
    if not user:
        return jsonify({"error": "user tidak ditemukan"}), 404

    payload = user.to_dict()
    payload["orders_count"] = len(user.orders)
    return jsonify({"user": payload}), 200


@app.route("/users/<user_id>", methods=["PUT"])
def update_user(user_id):
    uid = parse_uuid(user_id)
    if not uid:
        return jsonify({"error": "format user_id tidak valid (harus UUID)"}), 400

    user = db.session.get(User, uid)
    if not user:
        return jsonify({"error": "user tidak ditemukan"}), 404

    data = request.get_json(silent=True) or {}

    if "name" in data:
        new_name = (data.get("name") or "").strip()
        if not new_name:
            return jsonify({"error": "name tidak boleh kosong"}), 400
        user.name = new_name

    if "email" in data:
        new_email = (data.get("email") or "").strip().lower()
        if not new_email:
            return jsonify({"error": "email tidak boleh kosong"}), 400
        existing = User.query.filter(User.email == new_email, User.id != user.id).first()
        if existing:
            return jsonify({"error": "email sudah digunakan oleh user lain"}), 409
        user.email = new_email

    if "password" in data and data["password"]:
        if len(data["password"]) < 6:
            return jsonify({"error": "password minimal 6 karakter"}), 400
        user.set_password(data["password"])

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal memperbarui user"}), 409

    return jsonify({"message": "user berhasil diperbarui", "user": user.to_dict()}), 200


@app.route("/users/<user_id>", methods=["DELETE"])
def delete_user(user_id):
    uid = parse_uuid(user_id)
    if not uid:
        return jsonify({"error": "format user_id tidak valid (harus UUID)"}), 400

    user = db.session.get(User, uid)
    if not user:
        return jsonify({"error": "user tidak ditemukan"}), 404

    if user.orders:
        return jsonify({
            "error": "user tidak dapat dihapus karena masih memiliki riwayat order"
        }), 409

    try:
        db.session.delete(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "user masih terhubung dengan data lain"}), 409

    return jsonify({"message": "user berhasil dihapus"}), 200


# =====================================================================
# 2. CATEGORIES (GET, POST, PUT, DELETE)
# =====================================================================
@app.route("/categories", methods=["GET"])
def get_categories():
    active_param = request.args.get("is_active")
    query = Category.query

    if active_param is not None:
        if active_param.lower() in {"true", "1"}:
            query = query.filter(Category.is_active.is_(True))
        elif active_param.lower() in {"false", "0"}:
            query = query.filter(Category.is_active.is_(False))
        else:
            return jsonify({"error": "parameter is_active harus true atau false"}), 400

    categories = query.order_by(Category.name.asc()).all()
    return jsonify({
        "count": len(categories),
        "categories": [c.to_dict() for c in categories],
    }), 200


@app.route("/categories/<category_id>", methods=["GET"])
def get_category_detail(category_id):
    cid = parse_uuid(category_id)
    if not cid:
        return jsonify({"error": "format category_id tidak valid (harus UUID)"}), 400

    category = db.session.get(Category, cid)
    if not category:
        return jsonify({"error": "kategori tidak ditemukan"}), 404

    payload = category.to_dict()
    payload["products"] = [p.to_dict() for p in category.products]
    return jsonify({"category": payload}), 200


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


@app.route("/categories/<category_id>", methods=["PUT"])
def update_category(category_id):
    cid = parse_uuid(category_id)
    if not cid:
        return jsonify({"error": "format category_id tidak valid (harus UUID)"}), 400

    category = db.session.get(Category, cid)
    if not category:
        return jsonify({"error": "kategori tidak ditemukan"}), 404

    data = request.get_json(silent=True) or {}

    if "name" in data:
        new_name = (data.get("name") or "").strip()
        if not new_name:
            return jsonify({"error": "name kategori tidak boleh kosong"}), 400
        dup = Category.query.filter(Category.name == new_name, Category.id != category.id).first()
        if dup:
            return jsonify({"error": "nama kategori sudah digunakan"}), 409
        category.name = new_name

    if "slug" in data:
        category.slug = (data.get("slug") or "").strip().lower() or None

    if "is_active" in data:
        if not isinstance(data["is_active"], bool):
            return jsonify({"error": "is_active harus boolean (true/false)"}), 400
        category.is_active = data["is_active"]

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal memperbarui kategori"}), 409

    return jsonify({"message": "kategori berhasil diperbarui", "category": category.to_dict()}), 200


@app.route("/categories/<category_id>", methods=["DELETE"])
def delete_category(category_id):
    cid = parse_uuid(category_id)
    if not cid:
        return jsonify({"error": "format category_id tidak valid (harus UUID)"}), 400

    category = db.session.get(Category, cid)
    if not category:
        return jsonify({"error": "kategori tidak ditemukan"}), 404

    if category.products:
        return jsonify({
            "error": "kategori tidak dapat dihapus karena masih memiliki produk aktif"
        }), 409

    db.session.delete(category)
    db.session.commit()
    return jsonify({"message": "kategori berhasil dihapus"}), 200


# =====================================================================
# 3. PRODUCTS (GET, POST, PUT, DELETE)
# =====================================================================
@app.route("/products", methods=["GET"])
def get_products():
    query = Product.query

    category_id = request.args.get("category_id")
    if category_id:
        cid = parse_uuid(category_id)
        if not cid:
            return jsonify({"error": "format category_id tidak valid"}), 400
        query = query.filter(Product.category_id == cid)

    search = (request.args.get("q") or "").strip()
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))

    if request.args.get("in_stock", "").lower() == "true":
        query = query.filter(Product.stock > 0)

    min_price = request.args.get("min_price")
    if min_price is not None:
        val = parse_decimal(min_price)
        if val is None or val < 0:
            return jsonify({"error": "min_price tidak valid"}), 400
        query = query.filter(Product.price >= val)

    max_price = request.args.get("max_price")
    if max_price is not None:
        val = parse_decimal(max_price)
        if val is None or val < 0:
            return jsonify({"error": "max_price tidak valid"}), 400
        query = query.filter(Product.price <= val)

    products = query.order_by(Product.name.asc()).all()
    results = []
    for p in products:
        item = p.to_dict()
        item["category_name"] = p.category.name if p.category else None
        results.append(item)

    return jsonify({"count": len(results), "products": results}), 200


@app.route("/products/<product_id>", methods=["GET"])
def get_product_detail(product_id):
    pid = parse_uuid(product_id)
    if not pid:
        return jsonify({"error": "format product_id tidak valid (harus UUID)"}), 400

    product = db.session.get(Product, pid)
    if not product:
        return jsonify({"error": "produk tidak ditemukan"}), 404

    payload = product.to_dict()
    payload["category"] = product.category.to_dict() if product.category else None
    return jsonify({"product": payload}), 200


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
        return jsonify({"error": "format category_id tidak valid (harus UUID)"}), 400

    category = db.session.get(Category, cid)
    if not category:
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
        return jsonify({"error": "gagal menyimpan produk karena melanggar constraint database"}), 400

    return jsonify({"message": "produk berhasil dibuat", "product": product.to_dict()}), 201


@app.route("/products/<product_id>", methods=["PUT"])
def update_product(product_id):
    pid = parse_uuid(product_id)
    if not pid:
        return jsonify({"error": "format product_id tidak valid (harus UUID)"}), 400

    product = db.session.get(Product, pid)
    if not product:
        return jsonify({"error": "produk tidak ditemukan"}), 404

    data = request.get_json(silent=True) or {}

    if "category_id" in data:
        cid = parse_uuid(data.get("category_id"))
        if not cid:
            return jsonify({"error": "format category_id tidak valid"}), 400
        if not db.session.get(Category, cid):
            return jsonify({"error": "category_id tidak ditemukan"}), 404
        product.category_id = cid

    if "name" in data:
        new_name = (data.get("name") or "").strip()
        if not new_name:
            return jsonify({"error": "name produk tidak boleh kosong"}), 400
        dup = Product.query.filter(Product.name == new_name, Product.id != product.id).first()
        if dup:
            return jsonify({"error": "nama produk sudah digunakan"}), 409
        product.name = new_name

    if "price" in data:
        price = parse_decimal(data.get("price"))
        if price is None or price < 0:
            return jsonify({"error": "price harus berupa angka >= 0"}), 400
        product.price = price

    if "stock" in data:
        try:
            stock = int(data.get("stock"))
        except (ValueError, TypeError):
            return jsonify({"error": "stock harus bilangan bulat"}), 400
        if stock < 0:
            return jsonify({"error": "stock tidak boleh negatif"}), 400
        product.stock = stock

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal memperbarui produk"}), 409

    return jsonify({"message": "produk berhasil diperbarui", "product": product.to_dict()}), 200


@app.route("/products/<product_id>", methods=["DELETE"])
def delete_product(product_id):
    pid = parse_uuid(product_id)
    if not pid:
        return jsonify({"error": "format product_id tidak valid (harus UUID)"}), 400

    product = db.session.get(Product, pid)
    if not product:
        return jsonify({"error": "produk tidak ditemukan"}), 404

    if product.order_items:
        return jsonify({
            "error": "produk tidak dapat dihapus karena sudah tercatat pada transaksi order_items"
        }), 409

    try:
        db.session.delete(product)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "produk masih terhubung dengan order_items"}), 409

    return jsonify({"message": "produk berhasil dihapus"}), 200


# =====================================================================
# 4. ORDERS & ORDER ITEMS (GET, POST, PUT, DELETE)
# =====================================================================
@app.route("/orders", methods=["GET"])
def get_orders():
    query = Order.query

    user_id = request.args.get("user_id")
    if user_id:
        uid = parse_uuid(user_id)
        if not uid:
            return jsonify({"error": "format user_id tidak valid"}), 400
        query = query.filter(Order.user_id == uid)

    status = (request.args.get("status") or "").strip().lower()
    if status:
        if status not in VALID_ORDER_STATUSES:
            return jsonify({"error": f"status harus salah satu dari {sorted(VALID_ORDER_STATUSES)}"}), 400
        query = query.filter(Order.status == status)

    orders = query.order_by(Order.order_date.desc()).all()
    return jsonify({
        "count": len(orders),
        "orders": [serialize_order(o) for o in orders],
    }), 200


@app.route("/orders/<order_id>", methods=["GET"])
def get_order_detail(order_id):
    oid = parse_uuid(order_id)
    if not oid:
        return jsonify({"error": "format order_id tidak valid (harus UUID)"}), 400

    order = db.session.get(Order, oid)
    if not order:
        return jsonify({"error": "order tidak ditemukan"}), 404

    return jsonify({"order": serialize_order(order)}), 200


@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    items_payload = data.get("items")

    uid = parse_uuid(user_id)
    if not uid:
        return jsonify({"error": "user_id wajib diisi dengan format UUID valid"}), 400

    user = db.session.get(User, uid)
    if not user:
        return jsonify({"error": "user tidak ditemukan"}), 404

    if not isinstance(items_payload, list) or len(items_payload) == 0:
        return jsonify({"error": "items wajib berupa array dan minimal berisi 1 produk"}), 400

    aggregated_qty = {}
    for entry in items_payload:
        pid = parse_uuid(entry.get("product_id"))
        if not pid:
            return jsonify({"error": "terdapat product_id dengan format UUID tidak valid"}), 400
        try:
            qty = int(entry.get("quantity", 0))
        except (ValueError, TypeError):
            return jsonify({"error": "quantity harus bilangan bulat"}), 400
        if qty <= 0:
            return jsonify({"error": "quantity setiap item harus > 0"}), 400
        aggregated_qty[pid] = aggregated_qty.get(pid, 0) + qty

    total_amount = Decimal("0.00")
    order_items_to_create = []

    for pid, qty in aggregated_qty.items():
        product = db.session.get(Product, pid)
        if not product:
            return jsonify({"error": f"produk {pid} tidak ditemukan"}), 404
        if product.stock < qty:
            return jsonify({
                "error": f"stok produk '{product.name}' tidak mencukupi (tersedia: {product.stock}, diminta: {qty})"
            }), 409

        locked_price = Decimal(product.price)
        total_amount += locked_price * qty
        product.stock -= qty

        order_items_to_create.append(
            OrderItem(product_id=pid, quantity=qty, unit_price=locked_price)
        )

    order = Order(user_id=uid, total_amount=total_amount, status="pending")
    order.items = order_items_to_create

    try:
        db.session.add(order)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "gagal membuat order karena konflik transaksi"}), 400

    return jsonify({"message": "order berhasil dibuat", "order": serialize_order(order)}), 201


@app.route("/orders/<order_id>", methods=["PUT"])
def update_order_status(order_id):
    oid = parse_uuid(order_id)
    if not oid:
        return jsonify({"error": "format order_id tidak valid (harus UUID)"}), 400

    order = db.session.get(Order, oid)
    if not order:
        return jsonify({"error": "order tidak ditemukan"}), 404

    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip().lower()

    if new_status not in VALID_ORDER_STATUSES:
        return jsonify({
            "error": f"status tidak valid; pilihan: {sorted(VALID_ORDER_STATUSES)}"
        }), 400

    if order.status == "cancelled" and new_status != "cancelled":
        return jsonify({"error": "order yang sudah cancelled tidak dapat diubah statusnya"}), 409

    if order.status == "delivered" and new_status == "cancelled":
        return jsonify({"error": "order yang sudah delivered tidak dapat dibatalkan"}), 409

    if new_status == "cancelled" and order.status != "cancelled":
        for item in order.items:
            if item.product:
                item.product.stock += item.quantity

    order.status = new_status
    db.session.commit()

    return jsonify({"message": "status order berhasil diperbarui", "order": serialize_order(order)}), 200


@app.route("/orders/<order_id>/items/<product_id>", methods=["PUT"])
def update_order_item_quantity(order_id, product_id):
    oid = parse_uuid(order_id)
    pid = parse_uuid(product_id)
    if not oid or not pid:
        return jsonify({"error": "format order_id atau product_id tidak valid"}), 400

    order = db.session.get(Order, oid)
    if not order:
        return jsonify({"error": "order tidak ditemukan"}), 404

    if order.status != "pending":
        return jsonify({"error": "item hanya dapat diubah jika order masih berstatus 'pending'"}), 409

    order_item = db.session.get(OrderItem, (oid, pid))
    if not order_item:
        return jsonify({"error": "item produk tidak ditemukan pada order ini"}), 404

    data = request.get_json(silent=True) or {}
    try:
        new_qty = int(data.get("quantity", 0))
    except (ValueError, TypeError):
        return jsonify({"error": "quantity harus bilangan bulat"}), 400

    if new_qty <= 0:
        return jsonify({"error": "quantity harus > 0 (gunakan DELETE untuk menghapus item)"}), 400

    diff = new_qty - order_item.quantity
    product = order_item.product
    if diff > 0 and product.stock < diff:
        return jsonify({"error": f"stok '{product.name}' tidak mencukupi untuk penambahan"}), 409

    product.stock -= diff
    order_item.quantity = new_qty
    order_item.updated_at = utc_now()

    order.total_amount = sum(
        (Decimal(i.unit_price) * i.quantity for i in order.items),
        Decimal("0.00"),
    )
    db.session.commit()

    return jsonify({"message": "item order berhasil diperbarui", "order": serialize_order(order)}), 200


@app.route("/orders/<order_id>/items/<product_id>", methods=["DELETE"])
def delete_order_item(order_id, product_id):
    oid = parse_uuid(order_id)
    pid = parse_uuid(product_id)
    if not oid or not pid:
        return jsonify({"error": "format order_id atau product_id tidak valid"}), 400

    order = db.session.get(Order, oid)
    if not order:
        return jsonify({"error": "order tidak ditemukan"}), 404

    if order.status != "pending":
        return jsonify({"error": "item hanya dapat dihapus jika order masih berstatus 'pending'"}), 409

    if len(order.items) <= 1:
        return jsonify({"error": "order minimal harus memiliki 1 item; hapus order jika ingin membatalkan seluruhnya"}), 409

    order_item = db.session.get(OrderItem, (oid, pid))
    if not order_item:
        return jsonify({"error": "item tidak ditemukan pada order ini"}), 404

    if order_item.product:
        order_item.product.stock += order_item.quantity

    db.session.delete(order_item)
    db.session.flush()

    order.total_amount = sum(
        (Decimal(i.unit_price) * i.quantity for i in order.items),
        Decimal("0.00"),
    )
    db.session.commit()

    return jsonify({"message": "item berhasil dihapus dari order", "order": serialize_order(order)}), 200


@app.route("/orders/<order_id>", methods=["DELETE"])
def delete_order(order_id):
    oid = parse_uuid(order_id)
    if not oid:
        return jsonify({"error": "format order_id tidak valid (harus UUID)"}), 400

    order = db.session.get(Order, oid)
    if not order:
        return jsonify({"error": "order tidak ditemukan"}), 404

    if order.status in {"shipped", "delivered"}:
        return jsonify({"error": f"order dengan status '{order.status}' tidak boleh dihapus"}), 409

    if order.status != "cancelled":
        for item in order.items:
            if item.product:
                item.product.stock += item.quantity

    db.session.delete(order)
    db.session.commit()
    return jsonify({"message": "order dan seluruh order_items berhasil dihapus"}), 200