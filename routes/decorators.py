import os
import jwt
from functools import wraps
from flask import request, jsonify, g
from app import app
from models import User


def generate_token(user):
    """Generate JWT token untuk user yang sudah login. Payload: sub (str user.id), iat, exp (iat + 3 jam)."""
    import datetime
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
        )
        return payload, None
    except jwt.ExpiredSignatureError:
        return None, "Token has expired."
    except jwt.InvalidTokenError:
        return None, "Token is invalid."
    except Exception:
        return None, "Could not process token."
