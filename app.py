import os
import click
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

from routes.user_routes import register as register_user  # noqa: E402
app.add_url_rule(
    "/register",
    endpoint="public_register",
    view_func=register_user,
    methods=["POST"],
)


@app.cli.command("create-admin")
@click.option("--username", prompt=True, help="Administrator username.")
@click.option("--name", prompt=True, help="Administrator name.")
@click.option("--email", prompt=True, help="Administrator email.")
@click.option(
    "--password",
    prompt=True,
    hide_input=True,
    confirmation_prompt=True,
    help="Administrator password.",
)
@click.option(
    "--promote",
    is_flag=True,
    help="Explicitly allow promoting an existing non-admin account.",
)
def create_admin(username, name, email, password, promote):
    """Create an administrator or explicitly promote an existing account."""
    from sqlalchemy.exc import IntegrityError, SQLAlchemyError
    from app import db
    from models import User
    from routes.helpers import validate_user_payload

    errors, values = validate_user_payload({
        "username": username,
        "name": name,
        "email": email,
        "password": password,
    })
    if errors:
        raise click.UsageError("; ".join(errors))

    existing_user = User.query.filter_by(email=values["email"]).first()
    if existing_user is not None:
        if existing_user.role == "admin":
            click.echo("The existing user is already an admin.")
            return

        click.echo(
            f"Existing user: username={existing_user.username}, "
            f"email={existing_user.email}, role={existing_user.role}"
        )
        if not promote:
            click.confirm(
                "Email sudah terdaftar. Promosikan user ini menjadi admin?",
                abort=True,
            )

        try:
            existing_user.role = "admin"
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            app.logger.exception("Database constraint error while promoting admin")
            raise click.ClickException(
                "Could not promote the user because of a database conflict."
            )
        except SQLAlchemyError:
            db.session.rollback()
            app.logger.exception("Database error while promoting admin")
            raise click.ClickException(
                "Could not promote the user due to a database error."
            )

        click.echo("User promoted to admin.")
        return

    existing_username = User.query.filter_by(
        username=values["username"]
    ).first()
    if existing_username is not None:
        raise click.ClickException("username is already registered.")

    user = User(
        username=values["username"],
        name=values["name"],
        email=values["email"],
        role="admin",
    )
    user.set_password(values["password"])

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        app.logger.exception("Database constraint error while creating admin")
        raise click.ClickException(
            "Could not create admin because the username or email conflicts with an existing account."
        )
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Database error while creating admin")
        raise click.ClickException(
            "Could not create admin due to a database error."
        )

    click.echo("Admin created successfully.")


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