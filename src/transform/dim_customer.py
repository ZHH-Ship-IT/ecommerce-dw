import logging
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.tables import DimCustomer

logger = logging.getLogger(__name__)

SCD_TRACKED_COLS = [
    "first_name", "last_name", "email", "phone",
    "address_line1", "city", "state", "postal_code",
    "country", "segment", "loyalty_tier",
]


def _columns_changed(current_row, incoming: dict) -> bool:
    """Check if any SCD-tracked column differs."""
    for col in SCD_TRACKED_COLS:
        current_val = getattr(current_row, col, None)
        incoming_val = incoming.get(col)
        if str(current_val) != str(incoming_val):
            return True
    return False


def transform_customers(
    raw_customers: list[dict],
    session: Session,
    etl_timestamp: datetime,
) -> tuple[list[dict], list[dict]]:
    """SCD Type 2 transformation.

    Returns:
        (rows_to_expire, rows_to_insert)
        rows_to_expire: list of dicts with customer_sk and new valid_to
        rows_to_insert: list of dicts with full dim_customer column values
    """
    # Load current active customers from DB
    current_rows = session.query(DimCustomer).filter(
        DimCustomer.is_current == True
    ).all()

    current_map: dict[int, DimCustomer] = {r.customer_bk: r for r in current_rows}
    logger.info("Loaded %d current customers from DB", len(current_map))

    # Determine max existing surrogate key for new rows
    max_sk_result = session.execute(text("SELECT COALESCE(MAX(customer_sk), 0) FROM dim_customer")).scalar()
    next_sk = max_sk_result + 1

    rows_to_expire = []
    rows_to_insert = []

    for raw in raw_customers:
        bk = raw["customer_bk"]
        existing = current_map.get(bk)

        if existing is None:
            # New customer
            raw["customer_sk"] = next_sk
            raw["valid_from"] = etl_timestamp
            raw["valid_to"] = None
            raw["is_current"] = True
            raw["created_at"] = etl_timestamp
            raw.pop("scd_mutated", None)
            rows_to_insert.append(raw)
            next_sk += 1
        elif _columns_changed(existing, raw):
            # Existing customer with changes
            rows_to_expire.append({
                "customer_sk": existing.customer_sk,
                "valid_to": etl_timestamp,
                "is_current": False,
            })
            raw["customer_sk"] = next_sk
            raw["valid_from"] = etl_timestamp
            raw["valid_to"] = None
            raw["is_current"] = True
            raw["created_at"] = etl_timestamp
            raw.pop("scd_mutated", None)
            rows_to_insert.append(raw)
            next_sk += 1

    logger.info(
        "SCD Type 2: %d expire actions, %d inserts (unchanged: %d)",
        len(rows_to_expire), len(rows_to_insert),
        len(raw_customers) - len(rows_to_insert) - len(rows_to_expire),
    )
    return rows_to_expire, rows_to_insert
