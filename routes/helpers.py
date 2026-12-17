import re
import uuid
from decimal import Decimal, InvalidOperation
from flask import jsonify, request


def json_error_response(messages, status_code=400):
    if len(messages) == 1:
        payload = {"error": messages[0]}
    else:
        payload = {"errors": messages}
    return jsonify(payload), status_code


def parse_uuid(value):
    if value is None:
        return None
    try:
        return uuid.UUID(str(value).strip())
    except (ValueError, TypeError, AttributeError):
        return None


def parse_decimal(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError, AttributeError):
        return None


def get_json_dict():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def make_slug(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return cleaned or "category"