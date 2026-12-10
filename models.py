import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.dialects.postgresql import UUID
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


def utc_now():
    return datetime.now(timezone.utc)

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    orders = db.relationship("Order", back_populates="user", lazy=True)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "name": self.name,
            "email": self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = db.Column(db.String(120), nullable=False, unique=True)
    slug = db.Column(db.String(120), nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    products = db.relationship("Product", back_populates="category", lazy=True)

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "name": self.name,
            "slug": self.slug,
            "is_active": self.is_active,
        }


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category_id = db.Column(
        UUID(as_uuid=True),
        db.ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(120), nullable=False, unique=True)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)

    __table_args__ = (
        db.CheckConstraint("price >= 0", name="price_non_negative"),
        db.CheckConstraint("stock >= 0", name="stock_must_positive"),
    )

    category = db.relationship("Category", back_populates="products", lazy=True)
    order_items = db.relationship("OrderItem", back_populates="product", lazy=True)

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "category_id": str(self.category_id) if self.category_id else None,
            "name": self.name,
            "price": float(self.price) if isinstance(self.price, Decimal) else self.price,
            "stock": self.stock,
        }


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = db.Column(
        UUID(as_uuid=True),
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    total_amount = db.Column(db.Numeric(14, 2), nullable=False)
    order_date = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    status = db.Column(db.String(20), nullable=False, default="pending")

    __table_args__ = (
        db.CheckConstraint("total_amount >= 0", name="total_positive"),
        db.CheckConstraint(
            "status IN ('pending','processing','shipped','delivered','cancelled')",
            name="status_in_list",
        ),
    )

    user = db.relationship("User", back_populates="orders", lazy=True)
    items = db.relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        lazy=True,
    )

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "user_id": str(self.user_id) if self.user_id else None,
            "total_amount": float(self.total_amount) if isinstance(self.total_amount, Decimal) else self.total_amount,
            "order_date": self.order_date.isoformat() if self.order_date else None,
            "status": self.status,
        }


class OrderItem(db.Model):
    __tablename__ = "order_items"

    order_id = db.Column(
        UUID(as_uuid=True),
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        primary_key=True,
    )
    product_id = db.Column(
        UUID(as_uuid=True),
        db.ForeignKey("products.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(14, 2), nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="quantity_non_negative"),
        db.CheckConstraint("unit_price >= 0", name="unit_price_non_negative"),
    )

    order = db.relationship("Order", back_populates="items", lazy=True)
    product = db.relationship("Product", back_populates="order_items", lazy=True)

    def to_dict(self) -> dict:
        return {
            "order_id": str(self.order_id),
            "product_id": str(self.product_id),
            "quantity": self.quantity,
            "unit_price": float(self.unit_price) if isinstance(self.unit_price, Decimal) else self.unit_price,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }