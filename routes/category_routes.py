from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import Category
from routes.helpers import get_json_dict, make_slug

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

    if Category.query.filter_by(name=name).first() is not None:
        return jsonify({"error": "nama kategori sudah ada"}), 409

    category = Category(name=name, slug=slug, is_active=is_active)

    try:
        db.session.add(category)
        db.session.commit()
        db.session.refresh(category)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while creating category")
        return jsonify({"error": "gagal membuat kategori"}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while creating category")
        return jsonify({"error": "gagal membuat kategori"}), 500

    return jsonify({"message": "kategori berhasil dibuat", "category": category.to_dict()}), 201