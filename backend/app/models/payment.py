from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin
from app.models.enums import PaymentStatus


class Payment(TimestampMixin, Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)

    merchant_id: Mapped[int] = mapped_column(
        ForeignKey("merchants.id"),
        nullable=False,
        index=True,
    )

    external_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    order_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    invoice_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(20, 3),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
    )

    status: Mapped[PaymentStatus] = mapped_column(
        nullable=False,
    )

    method: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    amount_refunded: Mapped[Decimal] = mapped_column(
        Numeric(20, 3),
        nullable=False,
        default=Decimal("0"),
    )

    refund_status: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    captured: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    fee: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 3),
        nullable=True,
    )

    tax: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 3),
        nullable=True,
    )

    source_created_at: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )