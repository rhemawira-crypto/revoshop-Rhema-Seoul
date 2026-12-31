import os
import sys
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

os.environ["TESTING"] = "1"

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
from routes.decorators import generate_token  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(scope="session")
def app():
    flask_app.config["TESTING"] = True
    with flask_app.app_context():
        db.drop_all()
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
    db.session.rollback()
    db.session.remove()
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
def sample_admin(app):
    user = User(
        username="testadmin",
        email="admin@example.com",
        name="Test Admin",
        role="admin",
    )
    user.set_password("AdminPass123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture(scope="function")
def auth_headers(sample_user):
    token = generate_token(sample_user)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def admin_headers(sample_admin):
    token = generate_token(sample_admin)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def other_user(app):
    user = User(
        username="otheruser",
        email="other@example.com",
        name="Other User",
        role="customer",
    )
    user.set_password("OtherPass123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture(scope="function")
def other_auth_headers(other_user):
    token = generate_token(other_user)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def make_order():
    def _make(user, items, status="pending"):
        total_amount = sum(
            (Decimal(str(product.price)) * qty for product, qty in items),
            Decimal("0"),
        )
        order = Order(
            user_id=user.id,
            total_amount=total_amount,
            status=status,
        )
        db.session.add(order)
        db.session.flush()
        db.session.add_all([
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=qty,
                unit_price=Decimal(str(product.price)),
            )
            for product, qty in items
        ])
        db.session.commit()
        return order

    return _make


@pytest.fixture(scope="function")
def reload():
    def _reload(model, pk):
        db.session.expire_all()
        return db.session.get(model, pk)

    return _reload


@pytest.fixture(scope="function")
def make_product(app, sample_category):
    def _make(name, stock=10, price="50000", category=None):
        product = Product(
            name=name,
            category_id=(category or sample_category).id,
            price=Decimal(str(price)),
            stock=stock,
        )
        db.session.add(product)
        db.session.commit()
        return product

    return _make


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
