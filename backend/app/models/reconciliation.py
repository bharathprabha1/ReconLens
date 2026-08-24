from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Reconciliation(TimestampMixin, Base):
    __tablename__ = "reconciliations"

    id: Mapped[int] = mapped_column(primary_key=True)

    merchant_id: Mapped[int] = mapped_column(
        ForeignKey("merchants.id"),
        nullable=False,
        index=True,
    )

    reconciliation_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    total_internal_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )

    total_external_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )

    matched_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )

    unmatched_internal_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )

    unmatched_external_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )

    discrepancy_count: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )