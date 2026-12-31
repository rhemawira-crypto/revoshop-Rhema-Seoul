from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import Category, Order, OrderItem, Product
from routes.decorators import token_required, role_required
from routes.helpers import (
    get_json_dict,
    json_error_response,
    parse_uuid,
    validate_product_payload,
)

product_bp = Blueprint("products", __name__, url_prefix="/products")


@product_bp.route("", methods=["GET"])
@token_required
def get_products():
    products = Product.query.order_by(Product.name.asc()).all()
    results = [product.to_dict() for product in products]
    return jsonify({"count": len(results), "products": results}), 200


@product_bp.route("/<product_id>", methods=["GET"])
@token_required
def get_product_by_id(product_id):
    pid = parse_uuid(product_id)
    if pid is None:
        return jsonify({"error": "The product ID must be a valid UUID."}), 400

    product = db.session.get(Product, pid)
    if product is None:
        return jsonify({"error": "The requested product was not found."}), 404

    payload = product.to_dict()
    payload["category"] = (
        product.category.to_dict() if product.category is not None else None
    )
    return jsonify(payload), 200


@product_bp.route("", methods=["POST"])
@token_required
@role_required("admin")
def create_product():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    errors, values = validate_product_payload(data, require_all=True)
    if errors:
        return json_error_response(errors)

    category = db.session.get(Category, values["category_id"])
    if category is None:
        return jsonify({"error": "The specified category was not found."}), 404
    if category.is_active is False:
        return jsonify({"error": f"Category '{category.name}' is inactive."}), 400

    if Product.query.filter_by(name=values["name"]).first() is not None:
        return jsonify({"error": "A product with this name already exists."}), 409

    product = Product(
        category_id=values["category_id"],
        name=values["name"],
        price=values["price"],
        stock=values["stock"],
    )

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


@product_bp.route("/<product_id>", methods=["PUT"])
@token_required
@role_required("admin")
def update_product(product_id):
    pid = parse_uuid(product_id)
    if pid is None:
        return jsonify({"error": "The product ID must be a valid UUID."}), 400

    product = db.session.get(Product, pid)
    if product is None:
        return jsonify({"error": "The requested product was not found."}), 404

    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    errors, values = validate_product_payload(data, require_all=False)
    if errors:
        return json_error_response(errors)

    if "category_id" in values:
        category = db.session.get(Category, values["category_id"])
        if category is None:
            return jsonify({"error": "The specified category was not found."}), 404
        if category.is_active is False:
            return jsonify({"error": f"Category '{category.name}' is inactive."}), 400

    if "name" in values:
        duplicate = Product.query.filter(
            Product.name == values["name"],
            Product.id != pid,
        ).first()
        if duplicate is not None:
            return jsonify({"error": "A product with this name already exists."}), 409

    for field, value in values.items():
        setattr(product, field, value)

    try:
        db.session.commit()
        db.session.refresh(product)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while updating product")
        return jsonify({"error": "Could not update product because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while updating product")
        return jsonify({"error": "Could not update product due to a database error."}), 500

    return jsonify(product.to_dict()), 200


@product_bp.route("/<product_id>", methods=["DELETE"])
@token_required
@role_required("admin")
def delete_product(product_id):
    pid = parse_uuid(product_id)
    if pid is None:
        return jsonify({"error": "The product ID must be a valid UUID."}), 400

    product = db.session.get(Product, pid)
    if product is None:
        return jsonify({"error": "The requested product was not found."}), 404

    active_order_count = (
        db.session.query(db.func.count(OrderItem.order_id))
        .join(Order, Order.id == OrderItem.order_id)
        .filter(
            OrderItem.product_id == pid,
            Order.status.in_(("pending", "processing", "shipped")),
        )
        .scalar()
    ) or 0
    if active_order_count > 0:
        return jsonify({
            "error": (
                f"Cannot delete product: {active_order_count} active order(s) "
                "still reference it."
            )
        }), 400

    try:
        db.session.delete(product)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while deleting product")
        return jsonify({"error": "Could not delete product because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while deleting product")
        return jsonify({"error": "Could not delete product due to a database error."}), 500

    return jsonify({"message": "Product deleted successfully."}), 200
