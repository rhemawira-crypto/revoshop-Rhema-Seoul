from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import Category
from routes.helpers import get_json_dict, json_error_response, make_slug

category_bp = Blueprint("categories", __name__, url_prefix="/categories")


@category_bp.route("", methods=["GET"])
def get_categories():
    categories = Category.query.order_by(Category.name.asc()).all()
    results = []
    for c in categories:
        cat_dict = c.to_dict()
        cat_dict["products_count"] = len(c.products) if c.products is not None else 0
        results.append(cat_dict)
    return jsonify({"count": len(results), "categories": results}), 200


@category_bp.route("", methods=["POST"])
def create_category():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    raw_name = data.get("name")
    raw_slug = data.get("slug")
    raw_is_active = data.get("is_active")

    name = raw_name.strip() if isinstance(raw_name, str) else ""
    errors = []
    if not name:
        errors.append("name is required.")

    if raw_is_active is not None and not isinstance(raw_is_active, bool):
        errors.append("is_active must be a boolean (true or false).")

    if errors:
        return json_error_response(errors)

    if isinstance(raw_slug, str) and raw_slug.strip():
        slug = make_slug(raw_slug)
    else:
        slug = make_slug(name)

    if raw_is_active is None:
        is_active = True
    else:
        is_active = raw_is_active

    if Category.query.filter_by(name=name).first() is not None:
        return jsonify({"error": "A category with this name already exists."}), 409

    category = Category(name=name, slug=slug, is_active=is_active)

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