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
        "DATABASE_URL belum diatur. Salin .env.example ke .env lalu isi kredensial database."
    )
app.config["SQLALCHEMY_DATABASE_URI"] = db_uri
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


db = SQLAlchemy(app)
migrate = Migrate(app, db)

import models  # noqa: E402, F401
from routes import register_blueprints  # noqa: E402

register_blueprints(app)


@app.errorhandler(HTTPException)
def handle_http_error(error):
    status_code = error.code or 500
    message = (
        "Terjadi kesalahan pada server. Silakan coba lagi."
        if status_code >= 500
        else error.description
    )
    return jsonify({
        "error": error.name.lower().replace(" ", "_"),
        "message": message,
    }), status_code


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    db.session.rollback()
    app.logger.exception("Unhandled request error", exc_info=error)
    return jsonify({
        "error": "internal_server_error",
        "message": "Terjadi kesalahan pada server. Silakan coba lagi.",
    }), 500