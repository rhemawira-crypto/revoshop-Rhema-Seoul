from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import User
from routes.helpers import get_json_dict, json_error_response, parse_uuid

user_bp = Blueprint("users", __name__)


@user_bp.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok", "message": "RevoShop API Checkpoint 2"}), 200


@user_bp.route("/register", methods=["POST"])
def register():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    raw_username = data.get("username")
    raw_name = data.get("name")
    raw_email = data.get("email")
    raw_password = data.get("password")

    username = raw_username.strip() if isinstance(raw_username, str) else ""
    name = raw_name.strip() if isinstance(raw_name, str) else ""
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""

    errors = []
    if not username:
        errors.append("username is required.")
    if not name:
        errors.append("name is required.")
    if not email:
        errors.append("email is required.")
    if not password:
        errors.append("password is required.")
    elif len(password) < 6:
        errors.append("password must be at least 6 characters.")
    if errors:
        return json_error_response(errors)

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


@user_bp.route("/login", methods=["POST"])
def login():
    data = get_json_dict()
    if data is None:
        return json_error_response(["request body must be a JSON object."])

    raw_email = data.get("email")
    raw_password = data.get("password")
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""

    errors = []
    if not email:
        errors.append("email is required.")
    if not password:
        errors.append("password is required.")
    if errors:
        return json_error_response(errors)

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        return jsonify({"error": "Email or password is incorrect."}), 401

    return jsonify({"message": "Login successful.", "user": user.to_dict()}), 200


@user_bp.route("/users", methods=["GET"])
def get_users():
    users = User.query.order_by(User.created_at.desc()).all()
    results = []
    for u in users:
        user_dict = u.to_dict()
        user_dict["orders_count"] = len(u.orders) if u.orders is not None else 0
        results.append(user_dict)
    return jsonify({"count": len(results), "users": results}), 200

@user_bp.route("/users/<user_id>", methods=["GET"])
def get_user_by_id(user_id):
    uid = parse_uuid(user_id)
    if uid is None:
        return jsonify({"error": "user_id must be a valid UUID."}), 400

    user = db.session.get(User, uid)
    if user is None:
        return jsonify({"error": "User was not found."}), 404

    user_dict = user.to_dict()
    user_dict["orders_count"] = len(user.orders) if user.orders is not None else 0
    return jsonify({"user": user_dict}), 200