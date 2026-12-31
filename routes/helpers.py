import re
import uuid
from decimal import Decimal, InvalidOperation
from flask import jsonify, request


def validate_category_payload(data, require_all=True):
    values = {}
    errors = []

    if "name" in data or require_all:
        raw_name = data.get("name")
        name = raw_name.strip() if isinstance(raw_name, str) else ""
        if not name:
            errors.append("name is required.")
        elif len(name) > 120:
            errors.append("name must be 120 characters or fewer.")
        else:
            values["name"] = name

    if "slug" in data:
        values["slug"] = data["slug"]

    if "is_active" in data:
        is_active = data["is_active"]
        if not isinstance(is_active, bool):
            errors.append("is_active must be a boolean (true or false).")
        else:
            values["is_active"] = is_active
    elif require_all:
        values["is_active"] = True

    if errors:
        return errors, None
    return None, values


def validate_user_payload(data):
    values = {}
    errors = []

    raw_username = data.get("username")
    raw_name = data.get("name")
    raw_email = data.get("email")
    raw_password = data.get("password")

    username = raw_username.strip() if isinstance(raw_username, str) else ""
    name = raw_name.strip() if isinstance(raw_name, str) else ""
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""

    if not username:
        errors.append("username is required.")
    elif len(username) > 50:
        errors.append("username must be 50 characters or fewer.")
    else:
        values["username"] = username

    if not name:
        errors.append("name is required.")
    elif len(name) > 100:
        errors.append("name must be 100 characters or fewer.")
    else:
        values["name"] = name

    if not email:
        errors.append("email is required.")
    elif len(email) > 150:
        errors.append("email must be 150 characters or fewer.")
    elif re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) is None:
        errors.append("email must be a valid email address.")
    else:
        values["email"] = email

    if not password:
        errors.append("password is required.")
    elif len(password) < 6:
        errors.append("password must be at least 6 characters.")
    else:
        values["password"] = password

    if errors:
        return errors, None
    return None, values


def validate_product_payload(data, require_all=True):
    values = {}
    errors = []

    if "name" in data or require_all:
        raw_name = data.get("name")
        name = raw_name.strip() if isinstance(raw_name, str) else ""
        if not name:
            errors.append("name is required.")
        elif len(name) > 120:
            errors.append("name must be 120 characters or fewer.")
        else:
            values["name"] = name

    if "category_id" in data or require_all:
        if data.get("category_id") is None:
            errors.append("category_id is required.")
        else:
            category_id = parse_uuid(data.get("category_id"))
            if category_id is None:
                errors.append("category_id must be a valid UUID.")
            else:
                values["category_id"] = category_id

    if "price" in data or require_all:
        if data.get("price") is None:
            errors.append("price is required.")
        else:
            price = parse_decimal(data.get("price"))
            if price is None or not price.is_finite() or price < 0:
                errors.append("price must be a finite number greater than or equal to 0.")
            else:
                values["price"] = price

    if "stock" in data:
        stock_raw = data["stock"]
        if stock_raw is None and require_all:
            values["stock"] = 0
        elif isinstance(stock_raw, bool) or not isinstance(stock_raw, (int, str)):
            errors.append("stock must be a non-negative integer.")
        else:
            try:
                stock = int(stock_raw)
            except (ValueError, TypeError, OverflowError):
                errors.append("stock must be a non-negative integer.")
            else:
                if stock < 0:
                    errors.append("stock must be a non-negative integer.")
                else:
                    values["stock"] = stock
    elif require_all:
        values["stock"] = 0

    if errors:
        return errors, None
    return None, values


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
    cleaned = cleaned or "category"
    return cleaned[:120].rstrip("-")