import os
from dotenv import load_dotenv 
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

load_dotenv()

app = Flask(__name__)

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