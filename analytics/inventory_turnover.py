import logging

from .base import AnalyticsBase

logger = logging.getLogger(__name__)


class InventoryTurnoverAnalytics(AnalyticsBase):
    def turnover_ratio(self):
        sql = """
        WITH product_cogs AS (
            SELECT
                fo.product_sk,
                SUM(fo.quantity_ordered * dp.unit_cost) AS total_cogs
            FROM fact_orders fo
            JOIN dim_product dp ON fo.product_sk = dp.product_sk
            WHERE fo.order_status NOT IN ('cancelled', 'returned')
            GROUP BY fo.product_sk
        ),
        avg_inventory_value AS (
            SELECT
                product_sk,
                ROUND(AVG(total_value), 2) AS avg_inv_value
            FROM fact_inventory
            GROUP BY product_sk
        )
        SELECT
            dp.product_name,
            dp.sku,
            ROUND(pc.total_cogs, 2) AS annual_cogs,
            COALESCE(aiv.avg_inv_value, 0) AS avg_inventory_value,
            ROUND(
                pc.total_cogs / NULLIF(aiv.avg_inv_value, 0), 2
            ) AS turnover_ratio,
            ROUND(
                365 / NULLIF(pc.total_cogs / NULLIF(aiv.avg_inv_value, 0), 0), 0
            ) AS days_inventory_outstanding
        FROM product_cogs pc
        JOIN dim_product dp ON pc.product_sk = dp.product_sk
        LEFT JOIN avg_inventory_value aiv ON pc.product_sk = aiv.product_sk
        ORDER BY turnover_ratio DESC
        """
        return self.run_query(sql)

    def stock_out_risk(self):
        sql = """
        WITH latest_snapshot AS (
            SELECT
                product_sk,
                warehouse_code,
                quantity_on_hand,
                reorder_point,
                quantity_reserved,
                ROW_NUMBER() OVER (
                    PARTITION BY product_sk, warehouse_code
                    ORDER BY time_id DESC
                ) AS rn
            FROM fact_inventory
        )
        SELECT
            dp.product_name,
            dp.sku,
            ls.warehouse_code,
            ls.quantity_on_hand,
            ls.quantity_reserved,
            ls.reorder_point,
            CASE
                WHEN ls.quantity_on_hand = 0 THEN 'OUT OF STOCK'
                WHEN ls.quantity_on_hand <= ls.reorder_point THEN 'REORDER'
                WHEN ls.quantity_on_hand <= ls.reorder_point * 1.5 THEN 'LOW STOCK'
                ELSE 'HEALTHY'
            END AS stock_status
        FROM latest_snapshot ls
        JOIN dim_product dp ON ls.product_sk = dp.product_sk
        WHERE ls.rn = 1
          AND ls.quantity_on_hand <= ls.reorder_point * 1.5
        ORDER BY ls.quantity_on_hand ASC
        LIMIT 30
        """
        return self.run_query(sql)

    def warehouse_summary(self):
        sql = """
        WITH latest AS (
            SELECT
                warehouse_code,
                product_sk,
                total_value,
                ROW_NUMBER() OVER (
                    PARTITION BY warehouse_code, product_sk
                    ORDER BY time_id DESC
                ) AS rn
            FROM fact_inventory
        )
        SELECT
            warehouse_code,
            COUNT(DISTINCT product_sk) AS unique_products,
            SUM(total_value) AS total_inventory_value,
            ROUND(AVG(total_value), 2) AS avg_value_per_product
        FROM latest
        WHERE rn = 1
        GROUP BY warehouse_code
        ORDER BY total_inventory_value DESC
        """
        return self.run_query(sql)

    def slow_moving_products(self, limit: int = 20):
        sql = """
        WITH product_cogs AS (
            SELECT
                fo.product_sk,
                SUM(fo.quantity_ordered) AS total_sold
            FROM fact_orders fo
            WHERE fo.order_status NOT IN ('cancelled', 'returned')
            GROUP BY fo.product_sk
        ),
        current_stock AS (
            SELECT DISTINCT ON (product_sk, warehouse_code)
                product_sk,
                warehouse_code,
                quantity_on_hand,
                total_value
            FROM fact_inventory
            ORDER BY product_sk, warehouse_code, time_id DESC
        )
        SELECT
            dp.product_name,
            dp.sku,
            COALESCE(pc.total_sold, 0) AS total_units_sold,
            cs.warehouse_code,
            cs.quantity_on_hand,
            cs.total_value
        FROM dim_product dp
        LEFT JOIN product_cogs pc ON dp.product_sk = pc.product_sk
        JOIN current_stock cs ON dp.product_sk = cs.product_sk
        WHERE dp.is_active = true
        ORDER BY COALESCE(pc.total_sold, 0) ASC, cs.quantity_on_hand DESC
        LIMIT :limit
        """
        return self.run_query(sql, {"limit": limit})

    def run(self):
        logger.info("Running Inventory Turnover analytics...")
        self.print_results("Inventory Turnover Ratio", self.turnover_ratio())
        self.print_results("Stock-Out Risk (Top 30 at-risk products)", self.stock_out_risk())
        self.print_results("Warehouse Summary", self.warehouse_summary())
        self.print_results("Slow-Moving Products (Bottom 20)", self.slow_moving_products())
