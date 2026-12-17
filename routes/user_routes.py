from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import app, db
from models import User
from routes.helpers import get_json_dict, parse_uuid  #

user_bp = Blueprint("users", __name__)


@user_bp.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok", "message": "RevoShop API Checkpoint 2"}), 200


@user_bp.route("/register", methods=["POST"])
def register():
    data = get_json_dict()
    if data is None:
        return jsonify({"error": "request body harus berupa JSON object"}), 400

    raw_username = data.get("username")
    raw_name = data.get("name")
    raw_email = data.get("email")
    raw_password = data.get("password")

    username = raw_username.strip() if isinstance(raw_username, str) else ""
    name = raw_name.strip() if isinstance(raw_name, str) else ""
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""

    if not username or not name or not email or not password:
        return jsonify({"error": "username, name, email, dan password wajib diisi"}), 400

    if len(password) < 6:
        return jsonify({"error": "password minimal 6 karakter"}), 400

    if User.query.filter_by(email=email).first() is not None:
        return jsonify({"error": "email sudah terdaftar"}), 409

    if User.query.filter_by(username=username).first() is not None:
        return jsonify({"error": "username sudah terdaftar"}), 409

    user = User(username=username, name=name, email=email, role="customer")
    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while registering user")
        return jsonify({"error": "gagal mendaftarkan user"}), 409
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while registering user")
        return jsonify({"error": "gagal mendaftarkan user"}), 500

    return jsonify({"message": "registrasi berhasil", "user": user.to_dict()}), 201


@user_bp.route("/login", methods=["POST"])
def login():
    data = get_json_dict()
    if data is None:
        return jsonify({"error": "request body harus berupa JSON object"}), 400

    raw_email = data.get("email")
    raw_password = data.get("password")
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""

    if not email or not password:
        return jsonify({"error": "email dan password wajib diisi"}), 400

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        return jsonify({"error": "email atau password salah"}), 401

    return jsonify({"message": "login berhasil", "user": user.to_dict()}), 200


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
        return jsonify({"error": "format user_id tidak valid"}), 400

    user = db.session.get(User, uid)
    if user is None:
        return jsonify({"error": "user tidak ditemukan"}), 404

    user_dict = user.to_dict()
    user_dict["orders_count"] = len(user.orders) if user.orders is not None else 0
    return jsonify({"user": user_dict}), 200