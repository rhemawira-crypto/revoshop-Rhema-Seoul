from flask import Blueprint, jsonify, g
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import User
from routes.decorators import token_required, role_required
from routes.helpers import (
    get_json_dict,
    json_error_response,
    parse_uuid,
    validate_user_payload,
)

user_bp = Blueprint("users", __name__, url_prefix="/users")


@user_bp.route("", methods=["POST"])
def register():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    errors, values = validate_user_payload(data)
    if errors:
        return json_error_response(errors)

    username = values["username"]
    name = values["name"]
    email = values["email"]
    password = values["password"]

    conflicts = []
    if User.query.filter_by(email=email).first() is not None:
        conflicts.append("email is already registered.")

    if User.query.filter_by(username=username).first() is not None:
        conflicts.append("username is already registered.")
    if conflicts:
        return json_error_response(conflicts, 409)

    user = User(username=username, name=name, email=email, role="customer")
    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while registering user")
        return jsonify({
            "error": "Could not register user because the username or email conflicts with an existing account."
        }), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while registering user")
        return jsonify({"error": "Could not register user due to a database error."}), 500

    return jsonify({"message": "Registration completed successfully.", "user": user.to_dict()}), 201


@user_bp.route("", methods=["GET"])
@token_required
@role_required("admin")
def get_users():
    users = User.query.order_by(User.created_at.desc()).all()
    results = []
    for u in users:
        user_dict = u.to_dict()
        user_dict["orders_count"] = len(u.orders) if u.orders is not None else 0
        results.append(user_dict)
    return jsonify({"count": len(results), "users": results}), 200

@user_bp.route("/<user_id>", methods=["GET"])
@token_required
def get_user_by_id(user_id):
    uid = parse_uuid(user_id)
    if uid is None:
        return jsonify({"error": "user_id must be a valid UUID."}), 400

    if g.current_user.role != "admin" and g.current_user.id != uid:
        return jsonify({
            "error": "You do not have permission to access this resource."
        }), 403

    user = db.session.get(User, uid)
    if user is None:
        return jsonify({"error": "User was not found."}), 404

    user_dict = user.to_dict()
    user_dict["orders_count"] = len(user.orders) if user.orders is not None else 0
    return jsonify({"user": user_dict}), 200