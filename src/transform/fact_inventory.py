import logging
from datetime import datetime, UTC

logger = logging.getLogger(__name__)


def transform_inventory(
    raw_inventory: list[dict],
    time_map: dict[str, int],
    product_map: dict[int, int],
) -> list[dict]:
    """Resolve surrogate keys for time and product, compute derived columns."""
    if not raw_inventory:
        return []

    fact_rows = []
    for inv in raw_inventory:
        time_id = time_map.get(inv["snapshot_date"])
        product_sk = product_map.get(inv["product_bk"])
        if time_id is None or product_sk is None:
            continue

        qty_on_hand = inv["quantity_on_hand"]
        qty_reserved = inv["quantity_reserved"]
        unit_cost = float(inv["unit_cost"])

        fact_rows.append({
            "time_id": time_id,
            "product_sk": product_sk,
            "warehouse_code": inv["warehouse_code"],
            "quantity_on_hand": qty_on_hand,
            "quantity_available": qty_on_hand - qty_reserved,
            "quantity_reserved": qty_reserved,
            "reorder_point": inv["reorder_point"],
            "reorder_quantity": inv["reorder_quantity"],
            "unit_cost": unit_cost,
            "total_value": round(qty_on_hand * unit_cost, 2),
            "days_since_last_restock": inv["days_since_last_restock"],
            "etl_loaded_at": datetime.now(UTC),
        })

    logger.info("Transformed %d fact inventory rows", len(fact_rows))
    return fact_rows
