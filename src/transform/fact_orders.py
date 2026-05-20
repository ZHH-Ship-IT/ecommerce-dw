import logging
from datetime import datetime, UTC

logger = logging.getLogger(__name__)


def transform_orders(
    raw_orders: list[dict],
    raw_line_items: list[dict],
    time_map: dict[str, int],
    customer_map: dict[int, int],
    product_map: dict[int, int],
) -> list[dict]:
    """Join line items to orders, resolve surrogate keys, compute measures."""
    if not raw_line_items:
        return []

    # Index orders by order_id for fast lookup
    order_index: dict[int, dict] = {o["order_id"]: o for o in raw_orders}

    fact_rows = []
    for li in raw_line_items:
        order = order_index.get(li["order_id"])
        if not order:
            logger.warning("Line item %s references missing order %s", li, li["order_id"])
            continue

        # Time ID from order date (strip time)
        order_date = order["created_at"][:10]  # "YYYY-MM-DD"
        time_id = time_map.get(order_date)
        if time_id is None:
            logger.warning("Date %s not found in time dimension", order_date)
            continue

        customer_sk = customer_map.get(order["customer_bk"])
        product_sk = product_map.get(li["product_bk"])
        if customer_sk is None or product_sk is None:
            continue

        fact_rows.append({
            "time_id": time_id,
            "customer_sk": customer_sk,
            "product_sk": product_sk,
            "order_id": order["order_id"],
            "order_number": order["order_number"],
            "line_number": li["line_number"],
            "quantity_ordered": li["quantity_ordered"],
            "unit_price": li["unit_price"],
            "discount_pct": li["discount_pct"],
            "discount_amount": li["discount_amount"],
            "gross_amount": li["gross_amount"],
            "net_amount": li["net_amount"],
            "order_status": order["order_status"],
            "payment_method": order["payment_method"],
            "shipping_method": order["shipping_method"],
            "created_at": order["created_at"],
            "etl_loaded_at": datetime.now(UTC),
        })

    logger.info("Transformed %d fact order rows", len(fact_rows))
    return fact_rows
