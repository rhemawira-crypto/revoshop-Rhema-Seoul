import os
import sys
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

test_database_url = os.environ.get("TEST_DATABASE_URL")
if not test_database_url:
    raise RuntimeError(
        "TEST_DATABASE_URL is not configured. Set it in .env to a separate test database before running tests."
    )

os.environ["DATABASE_URL"] = test_database_url

project_root = Path(__file__).resolve().parents[1]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from app import app as flask_app, db  # noqa: E402
from models import Category, Order, OrderItem, Product, User  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(scope="session")
def app():
    flask_app.config["TESTING"] = True
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope="function")
def client(app):
    return app.test_client()


@pytest.fixture(scope="function", autouse=True)
def clean_db(app):
    yield
    with app.app_context():
        db.session.rollback()
        for model in (OrderItem, Order, Product, Category, User):
            db.session.query(model).delete(synchronize_session=False)
        db.session.commit()


@pytest.fixture(scope="function")
def sample_category(app):
    category = Category(name="Test Category", is_active=True)
    db.session.add(category)
    db.session.commit()
    return category


@pytest.fixture(scope="function")
def sample_user(app):
    user = User(
        username="testuser",
        email="test@example.com",
        name="Test User",
        role="customer",
    )
    user.set_password("TestPass123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture(scope="function")
def sample_product(app, sample_category):
    product = Product(
        name="Test Product",
        category_id=sample_category.id,
        price=Decimal("50000"),
        stock=10,
    )
    db.session.add(product)
    db.session.commit()
    return product
