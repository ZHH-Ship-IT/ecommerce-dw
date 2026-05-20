import logging
from datetime import datetime, UTC

logger = logging.getLogger(__name__)


def transform_suppliers(raw_suppliers: list[dict]) -> list[dict]:
    """Assign surrogate keys, deduplicate by supplier_bk."""
    if not raw_suppliers:
        return []

    seen: dict[int, dict] = {}
    for s in raw_suppliers:
        seen[s["supplier_bk"]] = s  # last wins

    rows = []
    for i, (bk, s) in enumerate(sorted(seen.items()), start=1):
        rows.append({
            "supplier_sk": i,
            "supplier_bk": bk,
            "supplier_name": s["supplier_name"],
            "contact_name": s.get("contact_name"),
            "contact_email": s.get("contact_email"),
            "contact_phone": s.get("contact_phone"),
            "address_line1": s.get("address_line1"),
            "city": s.get("city"),
            "state": s.get("state"),
            "postal_code": s.get("postal_code"),
            "country": s.get("country"),
            "rating": s.get("rating", 3),
            "is_active": s.get("is_active", True),
            "created_at": datetime.now(UTC),
            "updated_at": datetime.now(UTC),
        })

    logger.info("Transformed %d suppliers", len(rows))
    return rows
