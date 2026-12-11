from flask import jsonify
from sqlalchemy.exc import IntegrityError
from app import app, db
from models import User
from models.user import VALID_ROLES
from routes.helpers import get_json_dict


@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok", "message": "RevoShop API Checkpoint 2"}), 200


@app.route("/register", methods=["POST"])
def register():
    data = get_json_dict()
    if data is None:
        return jsonify({"error": "request body harus berupa JSON object"}), 400

    raw_name = data.get("name")
    raw_email = data.get("email")
    raw_password = data.get("password")
    raw_role = data.get("role")

    name = raw_name.strip() if isinstance(raw_name, str) else ""
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""
    role = raw_role.strip().lower() if isinstance(raw_role, str) and raw_role.strip() else "customer"

    if not name or not email or not password:
        return jsonify({"error": "name, email, dan password wajib diisi"}), 400

    if len(password) < 6:
        return jsonify({"error": "password minimal 6 karakter"}), 400

    if role not in VALID_ROLES:
        return jsonify({"error": f"role tidak valid; pilihan: {sorted(VALID_ROLES)}"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email sudah terdaftar"}), 409

    user = User(name=name, email=email, role=role)
    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
    except IntegrityError as e:
        db.session.rollback()
        detail_msg = str(e.orig) if getattr(e, "orig", None) else str(e)
        print("REGISTER INTEGRITY ERROR:", detail_msg)
        return jsonify({
        "error": "gagal mendaftarkan user",
        "detail": detail_msg,
        }), 409

    return jsonify({"message": "registrasi berhasil", "user": user.to_dict()}), 201


@app.route("/users", methods=["GET"])
def get_users():
    users = User.query.order_by(User.created_at.desc()).all()
    results = []
    for u in users:
        user_dict = u.to_dict()
        user_dict["orders_count"] = len(u.orders) if u.orders is not None else 0
        results.append(user_dict)
    return jsonify({"count": len(results), "users": results}), 200