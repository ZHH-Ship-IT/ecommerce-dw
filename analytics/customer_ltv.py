import logging

from .base import AnalyticsBase

logger = logging.getLogger(__name__)


class CustomerLtvAnalytics(AnalyticsBase):
    def top_customers_ltv(self, limit: int = 50):
        sql = """
        SELECT
            dc.customer_sk,
            dc.email,
            dc.segment,
            dc.loyalty_tier,
            CAST(MIN(dt.full_date) AS TEXT) AS first_purchase,
            CAST(MAX(dt.full_date) AS TEXT) AS last_purchase,
            COUNT(DISTINCT fo.order_id) AS total_orders,
            SUM(fo.net_amount) AS lifetime_value,
            ROUND(SUM(fo.net_amount) / NULLIF(COUNT(DISTINCT fo.order_id), 0), 2) AS avg_order_value
        FROM fact_orders fo
        JOIN dim_customer dc ON fo.customer_sk = dc.customer_sk
        JOIN dim_time dt ON fo.time_id = dt.time_id
        WHERE dc.is_current = true
          AND fo.order_status NOT IN ('cancelled', 'returned')
        GROUP BY dc.customer_sk, dc.email, dc.segment, dc.loyalty_tier
        ORDER BY lifetime_value DESC
        LIMIT :limit
        """
        return self.run_query(sql, {"limit": limit})

    def segment_analysis(self):
        sql = """
        SELECT
            dc.segment,
            COUNT(DISTINCT dc.customer_sk) AS customer_count,
            ROUND(AVG(sub.lifetime_value), 2) AS avg_ltv,
            ROUND(SUM(sub.lifetime_value), 2) AS total_revenue,
            ROUND(SUM(sub.lifetime_value) / COUNT(DISTINCT dc.customer_sk), 2) AS arpu
        FROM dim_customer dc
        LEFT JOIN LATERAL (
            SELECT COALESCE(SUM(fo.net_amount), 0) AS lifetime_value
            FROM fact_orders fo
            WHERE fo.customer_sk = dc.customer_sk
              AND fo.order_status NOT IN ('cancelled', 'returned')
        ) sub ON true
        WHERE dc.is_current = true
        GROUP BY dc.segment
        ORDER BY total_revenue DESC
        """
        return self.run_query(sql)

    def loyalty_distribution(self):
        sql = """
        SELECT
            loyalty_tier,
            COUNT(*) AS customer_count,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS pct
        FROM dim_customer
        WHERE is_current = true
        GROUP BY loyalty_tier
        ORDER BY customer_count DESC
        """
        return self.run_query(sql)

    def run(self):
        logger.info("Running Customer LTV analytics...")
        self.print_results("Top 50 Customers by LTV", self.top_customers_ltv())
        self.print_results("Segment Analysis", self.segment_analysis())
        self.print_results("Loyalty Tier Distribution", self.loyalty_distribution())
