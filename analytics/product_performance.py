import logging

from .base import AnalyticsBase

logger = logging.getLogger(__name__)


class ProductPerformanceAnalytics(AnalyticsBase):
    def top_products(self, limit: int = 20):
        sql = """
        SELECT
            dp.product_name,
            dp.sku,
            dc.category_name,
            COUNT(*) AS units_sold,
            COUNT(DISTINCT fo.order_id) AS order_count,
            SUM(fo.net_amount) AS total_revenue,
            ROUND(AVG(fo.unit_price), 2) AS avg_price
        FROM fact_orders fo
        JOIN dim_product dp ON fo.product_sk = dp.product_sk
        JOIN dim_category dc ON dp.category_sk = dc.category_sk
        WHERE fo.order_status NOT IN ('cancelled', 'returned')
        GROUP BY dp.product_sk, dp.product_name, dp.sku, dc.category_name
        ORDER BY total_revenue DESC
        LIMIT :limit
        """
        return self.run_query(sql, {"limit": limit})

    def margin_analysis(self, limit: int = 20):
        sql = """
        SELECT
            dp.product_name,
            dp.sku,
            dp.unit_cost,
            dp.unit_price,
            dp.margin_pct,
            SUM(fo.quantity_ordered) AS total_sold,
            SUM(fo.net_amount) AS revenue,
            ROUND(SUM(fo.net_amount) - SUM(fo.quantity_ordered * dp.unit_cost), 2) AS gross_profit
        FROM fact_orders fo
        JOIN dim_product dp ON fo.product_sk = dp.product_sk
        WHERE fo.order_status NOT IN ('cancelled', 'returned')
        GROUP BY dp.product_sk, dp.product_name, dp.sku,
                 dp.unit_cost, dp.unit_price, dp.margin_pct
        ORDER BY gross_profit DESC
        LIMIT :limit
        """
        return self.run_query(sql, {"limit": limit})

    def category_contribution(self):
        sql = """
        SELECT
            dc.category_name,
            dc.path,
            COUNT(DISTINCT dp.product_sk) AS product_count,
            SUM(fo.net_amount) AS revenue,
            ROUND(SUM(fo.net_amount) * 100.0 / SUM(SUM(fo.net_amount)) OVER(), 2) AS pct_of_total
        FROM fact_orders fo
        JOIN dim_product dp ON fo.product_sk = dp.product_sk
        JOIN dim_category dc ON dp.category_sk = dc.category_sk
        WHERE fo.order_status NOT IN ('cancelled', 'returned')
        GROUP BY dc.category_sk, dc.category_name, dc.path
        ORDER BY revenue DESC
        """
        return self.run_query(sql)

    def monthly_product_trend(self):
        sql = """
        WITH monthly AS (
            SELECT
                dt.year,
                dt.month,
                dt.month_name,
                dp.product_name,
                SUM(fo.net_amount) AS revenue
            FROM fact_orders fo
            JOIN dim_product dp ON fo.product_sk = dp.product_sk
            JOIN dim_time dt ON fo.time_id = dt.time_id
            WHERE fo.order_status NOT IN ('cancelled', 'returned')
            GROUP BY dt.year, dt.month, dt.month_name, dp.product_sk, dp.product_name
        ),
        ranked AS (
            SELECT *,
                RANK() OVER (PARTITION BY year, month ORDER BY revenue DESC) AS rnk
            FROM monthly
        )
        SELECT year, month, month_name, product_name, revenue
        FROM ranked
        WHERE rnk <= 5
        ORDER BY year, month, revenue DESC
        """
        return self.run_query(sql)

    def run(self):
        logger.info("Running Product Performance analytics...")
        self.print_results("Top 20 Products by Revenue", self.top_products())
        self.print_results("Product Margin Analysis (Top 20 by Gross Profit)", self.margin_analysis())
        self.print_results("Category Contribution", self.category_contribution())
        self.print_results("Top 5 Products per Month", self.monthly_product_trend())
