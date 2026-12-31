from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import Category, Product
from routes.decorators import token_required, role_required
from routes.helpers import (
    get_json_dict,
    json_error_response,
    make_slug,
    parse_uuid,
    validate_category_payload,
)

category_bp = Blueprint("categories", __name__, url_prefix="/categories")


@category_bp.route("", methods=["GET"])
@token_required
def get_categories():
    categories = Category.query.order_by(Category.name.asc()).all()
    results = []
    for c in categories:
        cat_dict = c.to_dict()
        cat_dict["products_count"] = len(c.products) if c.products is not None else 0
        results.append(cat_dict)
    return jsonify({"count": len(results), "categories": results}), 200


@category_bp.route("/<category_id>", methods=["GET"])
@token_required
def get_category_by_id(category_id):
    cid = parse_uuid(category_id)
    if cid is None:
        return jsonify({"error": "The category ID must be a valid UUID."}), 400

    category = db.session.get(Category, cid)
    if category is None:
        return jsonify({"error": "The requested category was not found."}), 404

    payload = category.to_dict()
    payload["products"] = [
        product.to_dict() for product in (category.products or [])
    ]
    return jsonify(payload), 200


@category_bp.route("", methods=["POST"])
@token_required
@role_required("admin")
def create_category():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    errors, values = validate_category_payload(data, require_all=True)
    if errors:
        return json_error_response(errors)

    raw_slug = values.get("slug")
    if isinstance(raw_slug, str) and raw_slug.strip():
        slug = make_slug(raw_slug)
    else:
        slug = make_slug(values["name"])

    if Category.query.filter_by(name=values["name"]).first() is not None:
        return jsonify({"error": "A category with this name already exists."}), 409

    category = Category(
        name=values["name"],
        slug=slug,
        is_active=values["is_active"],
    )

    try:
        db.session.add(category)
        db.session.commit()
        db.session.refresh(category)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while creating category")
        return jsonify({"error": "Could not create category because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while creating category")
        return jsonify({"error": "Could not create category due to a database error."}), 500

    return jsonify({"message": "Category created successfully.", "category": category.to_dict()}), 201


@category_bp.route("/<category_id>", methods=["PUT"])
@token_required
@role_required("admin")
def update_category(category_id):
    cid = parse_uuid(category_id)
    if cid is None:
        return jsonify({"error": "The category ID must be a valid UUID."}), 400

    category = db.session.get(Category, cid)
    if category is None:
        return jsonify({"error": "The requested category was not found."}), 404

    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    errors, values = validate_category_payload(data, require_all=False)
    if errors:
        return json_error_response(errors)

    if "slug" in values and not isinstance(values["slug"], str):
        return json_error_response(["slug must be a string."])

    name_changed = "name" in values and values["name"] != category.name
    if name_changed:
        duplicate = Category.query.filter(
            Category.name == values["name"],
            Category.id != cid,
        ).first()
        if duplicate is not None:
            return jsonify({"error": "A category with this name already exists."}), 409

    if "slug" in values:
        values["slug"] = make_slug(values["slug"])
    elif name_changed:
        values["slug"] = make_slug(values["name"])

    for field, value in values.items():
        setattr(category, field, value)

    try:
        db.session.commit()
        db.session.refresh(category)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while updating category")
        return jsonify({"error": "Could not update category because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while updating category")
        return jsonify({"error": "Could not update category due to a database error."}), 500

    return jsonify(category.to_dict()), 200


@category_bp.route("/<category_id>", methods=["DELETE"])
@token_required
@role_required("admin")
def delete_category(category_id):
    cid = parse_uuid(category_id)
    if cid is None:
        return jsonify({"error": "The category ID must be a valid UUID."}), 400

    category = db.session.get(Category, cid)
    if category is None:
        return jsonify({"error": "The requested category was not found."}), 404

    product_count = Product.query.filter_by(category_id=cid).count()
    if product_count > 0:
        return jsonify({
            "error": (
                f"Cannot delete category: {product_count} product(s) "
                "still assigned to it."
            )
        }), 400

    try:
        db.session.delete(category)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while deleting category")
        return jsonify({"error": "Could not delete category because of a database conflict."}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while deleting category")
        return jsonify({"error": "Could not delete category due to a database error."}), 500

    return jsonify({"message": "Category deleted successfully."}), 200
