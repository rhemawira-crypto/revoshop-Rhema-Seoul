from flask import Blueprint, jsonify

from models import User
from routes.decorators import generate_token
from routes.helpers import get_json_dict, json_error_response

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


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
