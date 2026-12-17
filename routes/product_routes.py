from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import Category, Product
from routes.helpers import (
    get_json_dict,
    json_error_response,
    parse_decimal,
    parse_uuid,
)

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
        return jsonify({"error": "The requested product was not found."}), 404
    return jsonify(product), 200


@product_bp.route("", methods=["POST"])
def create_product():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    raw_name = data.get("name")
    category_id = data.get("category_id")
    price_raw = data.get("price")
    stock_raw = data.get("stock")

    name = raw_name.strip() if isinstance(raw_name, str) else ""
    errors = []
    if not name:
        errors.append("name is required.")
    if len(name) > 120:
        errors.append("name must be 120 characters or fewer.")

    if category_id is None:
        errors.append("category_id is required.")
        cid = None
    else:
        cid = parse_uuid(category_id)
        if cid is None:
            errors.append("category_id must be a valid UUID.")

    if price_raw is None:
        errors.append("price is required.")
        price = None
    else:
        price = parse_decimal(price_raw)
        if price is None or not price.is_finite() or price < 0:
            errors.append("price must be a finite number greater than or equal to 0.")

    if stock_raw is None:
        stock = 0
    elif isinstance(stock_raw, bool) or not isinstance(stock_raw, (int, str)):
        errors.append("stock must be a non-negative integer.")
        stock = 0
    else:
        try:
            stock = int(stock_raw)
        except (ValueError, TypeError, OverflowError):
            errors.append("stock must be a non-negative integer.")
            stock = 0
        else:
            if stock < 0:
                errors.append("stock must be a non-negative integer.")

    if errors:
        return json_error_response(errors)

    category = db.session.get(Category, cid)
    if category is None:
        return jsonify({"error": "The specified category was not found."}), 404
    if category.is_active is False:
        return jsonify({"error": f"Category '{category.name}' is inactive."}), 400

    if Product.query.filter_by(name=name).first() is not None:
        return jsonify({"error": "A product with this name already exists."}), 409

    product = Product(category_id=cid, name=name, price=price, stock=stock)

    try:
        db.session.add(product)
        db.session.commit()
        db.session.refresh(product)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while creating product")
        return jsonify({"error": "Could not create product because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while creating product")
        return jsonify({"error": "Could not create product due to a database error."}), 500

    payload = product.to_dict()
    payload["category"] = (
        product.category.to_dict() if product.category is not None else None
    )
    return jsonify({"message": "Product created successfully.", "product": payload}), 201

