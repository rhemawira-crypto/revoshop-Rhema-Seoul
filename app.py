import os
from dotenv import load_dotenv 
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.exceptions import HTTPException

load_dotenv()

app = Flask(__name__)
app.config["PROPAGATE_EXCEPTIONS"] = False
db_uri = os.environ.get("DATABASE_URL")
if not db_uri:
    raise RuntimeError(
        "DATABASE_URL is not configured. Copy .env.example to .env and set the database connection string."
    )
secret_key = os.environ.get("SECRET_KEY")
if not secret_key:
    raise RuntimeError(
        "SECRET_KEY is not configured. Copy .env.example to .env and set a secret key."
    )
app.config["SECRET_KEY"] = secret_key

debug_mode = os.environ.get("FLASK_DEBUG", "False").strip().lower() in ("1", "true", "yes")
app.config["DEBUG"] = debug_mode

app.config["SQLALCHEMY_DATABASE_URI"] = db_uri
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


db = SQLAlchemy(app)
migrate = Migrate(app, db)

import models  # noqa: E402, F401
from routes import register_blueprints  # noqa: E402

register_blueprints(app)


@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok", "message": "RevoShop API Checkpoint 3"}), 200


@app.errorhandler(HTTPException)
def handle_http_error(error):
    status_code = error.code or 500
    messages = {
        400: "The request is invalid.",
        401: "Authentication is required.",
        403: "You are not allowed to access this resource.",
        404: "The requested resource was not found.",
        405: "This HTTP method is not allowed for this resource.",
        413: "The request body is too large.",
        415: "The request content type is not supported.",
        429: "Too many requests. Please try again later.",
    }
    message = (
        "An unexpected server error occurred. Please try again."
        if status_code >= 500
        else messages.get(status_code, "The request could not be completed.")
    )
    return jsonify({"error": message}), status_code


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    db.session.rollback()
    app.logger.exception("Unhandled request error", exc_info=error)
    return jsonify({
        "error": "An unexpected server error occurred. Please try again."
    }), 500


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])