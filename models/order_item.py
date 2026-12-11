from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.dialects.postgresql import UUID
from app import db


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
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=db.func.now(),
    )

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
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }