import logging
from datetime import datetime, UTC

logger = logging.getLogger(__name__)


def transform_products(
    raw_products: list[dict],
    category_map: dict[int, int],
    supplier_map: dict[int, int],
) -> list[dict]:
    """Resolve category_sk and supplier_sk from business keys, compute margin_pct."""
    if not raw_products:
        return []

    rows = []
    for i, p in enumerate(raw_products, start=1):
        price = float(p["unit_price"])
        cost = float(p["unit_cost"])
        margin = round((price - cost) / price * 100, 2) if price > 0 else 0

        rows.append({
            "product_sk": i,
            "product_bk": p["product_bk"],
            "product_name": p["product_name"],
            "description": p.get("description"),
            "sku": p["sku"],
            "category_sk": category_map[p["category_bk"]],
            "supplier_sk": supplier_map[p["supplier_bk"]],
            "unit_price": price,
            "unit_cost": cost,
            "margin_pct": margin,
            "weight_kg": p.get("weight_kg"),
            "is_active": p.get("is_active", True),
            "created_at": datetime.now(UTC),
            "updated_at": datetime.now(UTC),
        })

    logger.info("Transformed %d products", len(rows))
    return rows
