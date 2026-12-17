from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import Category, Product
from routes.helpers import get_json_dict, parse_uuid, parse_decimal

product_bp = Blueprint("products", __name__, url_prefix="/products")

# --- Checkpoint 2 scope: hardcoded "warm-up" product catalog (belum pakai DB) ---
HARDCODED_PRODUCTS = [
    {"id": 1, "name": "Wireless Mouse", "price": 249000.00, "stock": 150},
    {"id": 2, "name": "Mechanical Keyboard", "price": 895000.00, "stock": 75},
    {"id": 3, "name": "USB-C Hub", "price": 390000.00, "stock": 120},
    {"id": 4, "name": "Notebook (A5)", "price": 47500.00, "stock": 500},
    {"id": 5, "name": "Desk Lamp", "price": 324000.00, "stock": 90},
]


@product_bp.route("", methods=["GET"])
def get_products():
    return jsonify(HARDCODED_PRODUCTS), 200


@product_bp.route("/<int:product_id>", methods=["GET"])
def get_product_by_id(product_id):
    product = next((p for p in HARDCODED_PRODUCTS if p["id"] == product_id), None)
    if product is None:
        return jsonify({"error": "produk tidak ditemukan"}), 404
    return jsonify(product), 200


@product_bp.route("", methods=["POST"])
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

    if len(name) > 120:
        return jsonify({"error": "name maksimal 120 karakter"}), 400

    cid = parse_uuid(category_id)
    if cid is None:
        return jsonify({"error": "format category_id tidak valid"}), 400

    category = db.session.get(Category, cid)
    if category is None:
        return jsonify({"error": "category_id tidak ditemukan"}), 404
    if category.is_active is False:
        return jsonify({"error": f"kategori '{category.name}' sedang tidak aktif"}), 400

    price = parse_decimal(price_raw)
    if price is None or not price.is_finite() or price < 0:
        return jsonify({"error": "price harus berupa angka valid (bukan NaN/Infinity) dan >= 0"}), 400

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

    if Product.query.filter_by(name=name).first() is not None:
        return jsonify({"error": "nama produk sudah terdaftar"}), 409

    product = Product(category_id=cid, name=name, price=price, stock=stock)

    try:
        db.session.add(product)
        db.session.commit()
        db.session.refresh(product)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while creating product")
        return jsonify({"error": "gagal menyimpan produk"}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while creating product")
        return jsonify({"error": "gagal menyimpan produk"}), 500

    payload = product.to_dict()
    payload["category"] = (
        product.category.to_dict() if product.category is not None else None
    )
    return jsonify({"message": "produk berhasil dibuat", "product": payload}), 201

