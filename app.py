import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

app = Flask(__name__)

DEFAULT_DB_URI = "postgresql+psycopg2://postgres:postgres123@localhost:5432/revoshop_db"
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", DEFAULT_DB_URI)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Di-import setelah app dan db terdefinisi agar tidak terjadi circular import
import models  # noqa: E402, F401
import routes  # noqa: E402, F401