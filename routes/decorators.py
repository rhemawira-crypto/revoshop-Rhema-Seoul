import os
import uuid
import datetime
import jwt
from functools import wraps
from flask import request, jsonify, g
from app import app, db
from models import User


def generate_token(user):
    """Generate JWT token untuk user yang sudah login. Payload: sub (str user.id), iat, exp (iat + 3 jam)."""
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "sub": str(user.id),
        "iat": now,
        "exp": now + datetime.timedelta(hours=3),
    }
    token = jwt.encode(payload, app.config["SECRET_KEY"], algorithm="HS256")
    return token


def decode_token(token):
    """Decode & verify JWT token. Return (payload_dict, None) kalau valid, atau (None, error_message_string) kalau gagal."""
    try:
        payload = jwt.decode(
            token,
            app.config["SECRET_KEY"],
            algorithms=["HS256"],
            options={"require": ["exp", "iat", "sub"]},
        )
        return payload, None
    except jwt.ExpiredSignatureError:
        return None, "Token has expired."
    except jwt.InvalidTokenError:
        return None, "Token is invalid."
    except Exception:
        return None, "Could not process token."


def token_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        authorization = request.headers.get("Authorization")
        if authorization is None:
            return jsonify({"error": "Authorization header is missing."}), 401

        parts = authorization.strip().split()
        if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
            return jsonify({
                "error": "Authorization header must be in the format: Bearer <token>."
            }), 401

        token = parts[1]
        payload, error_message = decode_token(token)
        if payload is None:
            return jsonify({"error": error_message}), 401

        try:
            user_uuid = uuid.UUID(payload["sub"])
        except (KeyError, ValueError, TypeError, AttributeError):
            return jsonify({"error": "Token is invalid."}), 401

        user = db.session.get(User, user_uuid)
        if user is None:
            return jsonify({
                "error": "User associated with this token no longer exists."
            }), 401

        g.current_user = user
        return f(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles):
    """
    role_required harus dipasang SETELAH token_required dalam urutan decorator.

    Urutan penulisan yang benar:
        @token_required
        @role_required("admin")
        def delete_product(id):
            ...

    Dengan urutan ini, token_required dijalankan pertama dan menyimpan
    g.current_user, lalu role_required membacanya untuk pemeriksaan role fresh.
    """
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user = getattr(g, "current_user", None)
            if user is None:
                return jsonify({
                    "error": "Authentication is required."
                }), 401
            if user.role not in allowed_roles:
                return jsonify({
                    "error": "You do not have permission to access this resource."
                }), 403
            return f(*args, **kwargs)

        return wrapper

    return decorator
