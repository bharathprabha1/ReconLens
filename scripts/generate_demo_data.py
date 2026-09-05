from pathlib import Path
import csv
from datetime import date, timedelta
from decimal import Decimal

OUT = Path("data/demo")
OUT.mkdir(parents=True, exist_ok=True)

internal_file = OUT / "internal_60.csv"
external_file = OUT / "external_60.csv"

headers = [
    "external_id",
    "merchant_id",
    "amount",
    "currency",
    "transaction_date",
    "reference_id",
    "description",
]

rows_internal = []
rows_external = []

start_date = date(2026, 9, 1)

# ---------------------------------------------------------
# 54 NORMAL TRANSACTIONS
# ---------------------------------------------------------

for i in range(1, 55):
    merchant_id = ((i - 1) % 5) + 1
    transaction_date = start_date + timedelta(days=(i - 1) % 5)

    amount = Decimal("500") + Decimal((i % 10) * 100)
    reference = f"REF-{i:03d}"

    rows_internal.append({
        "external_id": f"PAY-{i:03d}",
        "merchant_id": merchant_id,
        "amount": f"{amount:.2f}",
        "currency": "INR",
        "transaction_date": transaction_date.isoformat(),
        "reference_id": reference,
        "description": "Customer payment",
    })

    rows_external.append({
        "external_id": f"SET-{i:03d}",
        "merchant_id": merchant_id,
        "amount": f"{amount:.2f}",
        "currency": "INR",
        "transaction_date": transaction_date.isoformat(),
        "reference_id": reference,
        "description": "Settlement received",
    })


# ---------------------------------------------------------
# 6 INTENTIONAL EXCEPTIONS
# ---------------------------------------------------------

difference_values = [
    Decimal("249"),
    Decimal("150"),
    Decimal("325"),
    Decimal("275"),
    Decimal("180"),
    Decimal("420"),
]

for offset, i in enumerate(range(55, 61)):
    merchant_id = ((i - 55) % 5) + 1

    # Put exception dates outside the normal 1-5 Sept range
    # so unrelated settlements don't become misleading candidates.
    transaction_date = date(2026, 9, 10 + offset)

    internal_amount = Decimal("1000") + Decimal(offset * 100)
    external_amount = internal_amount + difference_values[offset]

    reference = f"REF-{i:03d}"

    rows_internal.append({
        "external_id": f"PAY-{i:03d}",
        "merchant_id": merchant_id,
        "amount": f"{internal_amount:.2f}",
        "currency": "INR",
        "transaction_date": transaction_date.isoformat(),
        "reference_id": reference,
        "description": "Customer payment requiring investigation",
    })

    rows_external.append({
        "external_id": f"SET-{i:03d}",
        "merchant_id": merchant_id,
        "amount": f"{external_amount:.2f}",
        "currency": "INR",
        "transaction_date": transaction_date.isoformat(),
        "reference_id": f"SETREF-{i:03d}",
        "description": "Settlement requiring investigation",
    })


# ---------------------------------------------------------
# WRITE FILES
# ---------------------------------------------------------

with internal_file.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader()
    writer.writerows(rows_internal)

with external_file.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader()
    writer.writerows(rows_external)

print()
print("==========================================")
print("ReconLens Demo Dataset Created")
print("==========================================")
print(f"Internal : {internal_file}")
print(f"External : {external_file}")
print()
print(f"Internal records : {len(rows_internal)}")
print(f"External records : {len(rows_external)}")
print("Exact matches    : 54")
print("Exceptions       : 12")
print("Match rate       : 90.0%")
print()
print("Exception IDs:")
for i in range(55, 61):
    print(f"  PAY-{i:03d} -> SET-{i:03d}")
print("==========================================")
