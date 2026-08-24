from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class SettlementEntry(TimestampMixin, Base):
    __tablename__ = "settlement_entries"

    id: Mapped[int] = mapped_column(primary_key=True)

    settlement_id: Mapped[int] = mapped_column(
        ForeignKey("settlements.id"),
        nullable=False,
        index=True,
    )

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

    entry_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    reference_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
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

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )