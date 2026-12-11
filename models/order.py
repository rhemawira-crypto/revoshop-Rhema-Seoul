from datetime import datetime, timezone
from decimal import Decimal
import uuid
from sqlalchemy.dialects.postgresql import UUID
from app import db


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=db.text("gen_random_uuid()"),
    )
    user_id = db.Column(
        UUID(as_uuid=True),
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    total_amount = db.Column(db.Numeric(14, 2), nullable=False)
    order_date = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=db.func.now(),
    )
    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending",
        server_default=db.text("'pending'"),
    )

    __table_args__ = (
        db.CheckConstraint("total_amount >= 0", name="total_non_negative"),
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