from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app import app, db
from models import User
from routes.decorators import generate_token
from routes.helpers import (
    get_json_dict,
    json_error_response,
    validate_user_payload,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["POST"])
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
        return jsonify({
            "error": "Could not register user due to a database error."
        }), 500

    return jsonify({
        "message": "Registration completed successfully.",
        "user": user.to_dict(),
    }), 201


@auth_bp.route("/login", methods=["POST"])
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

    token = generate_token(user)
    return jsonify({
        "message": "Login successful.",
        "token": token,
        "user": user.to_dict(),
    }), 200
