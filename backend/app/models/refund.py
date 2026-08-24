from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin
from app.models.enums import RefundStatus


class Refund(TimestampMixin, Base):
    __tablename__ = "refunds"

    id: Mapped[int] = mapped_column(primary_key=True)

    merchant_id: Mapped[int] = mapped_column(
        ForeignKey("merchants.id"),
        nullable=False,
        index=True,
    )

    payment_id: Mapped[int] = mapped_column(
        ForeignKey("payments.id"),
        nullable=False,
        index=True,
    )

    external_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(20, 3),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
    )

    status: Mapped[RefundStatus] = mapped_column(
        nullable=False,
    )

    receipt: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    batch_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    acquirer_reference: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    source_created_at: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )