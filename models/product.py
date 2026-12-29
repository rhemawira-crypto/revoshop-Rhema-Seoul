import uuid
from decimal import Decimal
from sqlalchemy.dialects.postgresql import UUID
from app import db


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=db.text("gen_random_uuid()"),
    )
    category_id = db.Column(
    UUID(as_uuid=True),
    db.ForeignKey("categories.id", ondelete="RESTRICT"),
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
    order_items = db.relationship(
        "OrderItem",
        back_populates="product",
        lazy=True,
        passive_deletes=True,
    )

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "category_id": str(self.category_id) if self.category_id else None,
            "name": self.name,
            "price": float(self.price) if isinstance(self.price, Decimal) else self.price,
            "stock": self.stock,
        }