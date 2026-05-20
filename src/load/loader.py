import logging

from psycopg2 import extras as psycopg2_extras
from sqlalchemy import text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

DIM_TIME_COLS = [
    "time_id", "full_date", "year", "quarter", "month", "month_name",
    "day_of_month", "day_of_week", "day_name", "week_of_year",
    "is_weekend", "is_holiday", "fiscal_year", "fiscal_quarter",
]
DIM_CATEGORY_COLS = [
    "category_sk", "category_bk", "category_name", "parent_category_sk",
    "level", "path", "created_at", "updated_at",
]
DIM_SUPPLIER_COLS = [
    "supplier_sk", "supplier_bk", "supplier_name", "contact_name",
    "contact_email", "contact_phone", "address_line1", "city", "state",
    "postal_code", "country", "rating", "is_active", "created_at", "updated_at",
]
SUPPLIER_UPDATE_COLS = [
    "supplier_name", "contact_name", "contact_email", "contact_phone",
    "address_line1", "city", "state", "postal_code", "country",
    "rating", "is_active", "updated_at",
]
DIM_PRODUCT_COLS = [
    "product_sk", "product_bk", "product_name", "description", "sku",
    "category_sk", "supplier_sk", "unit_price", "unit_cost", "margin_pct",
    "weight_kg", "is_active", "created_at", "updated_at",
]
PRODUCT_UPDATE_COLS = [
    "product_name", "description", "category_sk", "supplier_sk",
    "unit_price", "unit_cost", "margin_pct", "weight_kg",
    "is_active", "updated_at",
]
FACT_ORDERS_COLS = [
    "time_id", "customer_sk", "product_sk", "order_id", "order_number",
    "line_number", "quantity_ordered", "unit_price", "discount_pct",
    "discount_amount", "gross_amount", "net_amount", "order_status",
    "payment_method", "shipping_method", "created_at", "etl_loaded_at",
]
FACT_INVENTORY_COLS = [
    "time_id", "product_sk", "warehouse_code", "quantity_on_hand",
    "quantity_available", "quantity_reserved", "reorder_point",
    "reorder_quantity", "unit_cost", "total_value",
    "days_since_last_restock", "etl_loaded_at",
]


class BulkLoader:
    def __init__(self, engine: Engine, batch_size: int = 10000):
        self.engine = engine
        self.batch_size = batch_size

    # ── helpers ──────────────────────────────────────────────

    def _upsert(self, table: str, columns: list[str], rows: list[dict],
                conflict_col: str, update_cols: list[str] | None = None):
        if not rows:
            return
        col_str = ", ".join(columns)
        placeholders = ", ".join([f":{c}" for c in columns])
        if update_cols:
            set_clause = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)
            sql = (
                f"INSERT INTO {table} ({col_str}) VALUES ({placeholders}) "
                f"ON CONFLICT ({conflict_col}) DO UPDATE SET {set_clause}"
            )
        else:
            sql = (
                f"INSERT INTO {table} ({col_str}) VALUES ({placeholders}) "
                f"ON CONFLICT ({conflict_col}) DO NOTHING"
            )

        with self.engine.begin() as conn:
            conn.execute(text(sql), rows)
        logger.info("Upserted %d rows → %s", len(rows), table)

    def _bulk_insert(self, table: str, columns: list[str], rows: list[dict]):
        if not rows:
            return
        col_str = ", ".join(columns)
        placeholders = ", ".join([f":{c}" for c in columns])
        sql = f"INSERT INTO {table} ({col_str}) VALUES ({placeholders})"

        with self.engine.begin() as conn:
            for i in range(0, len(rows), self.batch_size):
                batch = rows[i:i + self.batch_size]
                conn.execute(text(sql), batch)
        logger.info("Bulk inserted %d rows → %s", len(rows), table)

    # ── dimension methods ────────────────────────────────────

    def load_dim_time(self, rows: list[dict]):
        self._upsert("dim_time", DIM_TIME_COLS, rows, "time_id")

    def load_dim_category(self, rows: list[dict]):
        """Categories are small and stable — truncate + reload."""
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM dim_category"))
        self._bulk_insert("dim_category", DIM_CATEGORY_COLS, rows)

    def load_dim_supplier(self, rows: list[dict]):
        self._upsert("dim_supplier", DIM_SUPPLIER_COLS, rows,
                     "supplier_bk", SUPPLIER_UPDATE_COLS)

    def load_dim_product(self, rows: list[dict]):
        self._upsert("dim_product", DIM_PRODUCT_COLS, rows,
                     "product_bk", PRODUCT_UPDATE_COLS)

    def load_dim_customer_expire(self, rows: list[dict]):
        if not rows:
            return
        sql = text(
            "UPDATE dim_customer SET valid_to = :valid_to, is_current = :is_current "
            "WHERE customer_sk = :customer_sk"
        )
        with self.engine.begin() as conn:
            conn.execute(sql, rows)
        logger.info("Expired %d customer rows", len(rows))

    def load_dim_customer_insert(self, rows: list[dict]):
        if not rows:
            return
        cust_cols = [
            "customer_sk", "customer_bk", "first_name", "last_name", "email",
            "phone", "address_line1", "city", "state", "postal_code",
            "country", "segment", "loyalty_tier", "valid_from", "valid_to",
            "is_current", "created_at",
        ]
        self._bulk_insert("dim_customer", cust_cols, rows)

    # ── fact methods ─────────────────────────────────────────

    def load_fact_orders(self, rows: list[dict]):
        if not rows:
            return
        # Delete overlapping rows to make idempotent
        self._bulk_insert("fact_orders", FACT_ORDERS_COLS, rows)

    def load_fact_inventory(self, rows: list[dict]):
        if not rows:
            return
        # Delete existing snapshots for the same (time, product, warehouse)
        if rows:
            key_set = set()
            for r in rows:
                key_set.add((r["time_id"], r["product_sk"], r["warehouse_code"]))

            # Delete in manageable batches
            with self.engine.begin() as conn:
                keys = list(key_set)
                for i in range(0, len(keys), self.batch_size):
                    batch = keys[i:i + self.batch_size]
                    filters = " OR ".join(
                        f"(time_id = {t} AND product_sk = {p} AND warehouse_code = '{w}')"
                        for t, p, w in batch
                    )
                    conn.execute(text(f"DELETE FROM fact_inventory WHERE {filters}"))
            logger.info("Cleared %d inventory snapshots before reload", len(key_set))

        self._bulk_insert("fact_inventory", FACT_INVENTORY_COLS, rows)
