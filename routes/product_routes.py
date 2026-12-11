from flask import request, jsonify
from sqlalchemy.exc import IntegrityError
from app import app, db
from models import Category, Product
from routes.helpers import get_json_dict, parse_uuid, parse_decimal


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