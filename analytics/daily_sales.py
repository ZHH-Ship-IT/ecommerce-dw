import logging

from .base import AnalyticsBase

logger = logging.getLogger(__name__)


class DailySalesAnalytics(AnalyticsBase):
    def daily_revenue(self):
        sql = """
        SELECT
            dt.full_date,
            dt.year,
            dt.quarter,
            dt.month,
            dt.day_of_week,
            dt.day_name,
            COUNT(DISTINCT fo.order_id) AS order_count,
            SUM(fo.gross_amount) AS gross_revenue,
            SUM(fo.net_amount) AS net_revenue,
            SUM(fo.discount_amount) AS total_discounts,
            ROUND(AVG(fo.net_amount), 2) AS avg_order_value
        FROM fact_orders fo
        JOIN dim_time dt ON fo.time_id = dt.time_id
        WHERE fo.order_status NOT IN ('cancelled', 'returned')
        GROUP BY dt.full_date, dt.year, dt.quarter, dt.month,
                 dt.day_of_week, dt.day_name
        ORDER BY dt.full_date DESC
        LIMIT 30
        """
        return self.run_query(sql)

    def sales_by_category(self):
        sql = """
        SELECT
            dc.category_name,
            dc.path,
            COUNT(*) AS units_sold,
            SUM(fo.net_amount) AS revenue,
            ROUND(
                SUM(fo.net_amount) * 100.0 / SUM(SUM(fo.net_amount)) OVER(),
                2
            ) AS pct_of_total
        FROM fact_orders fo
        JOIN dim_product dp ON fo.product_sk = dp.product_sk
        JOIN dim_category dc ON dp.category_sk = dc.category_sk
        WHERE fo.order_status NOT IN ('cancelled', 'returned')
        GROUP BY dc.category_sk, dc.category_name, dc.path
        ORDER BY revenue DESC
        """
        return self.run_query(sql)

    def week_over_week(self):
        sql = """
        WITH weekly AS (
            SELECT
                dt.year,
                dt.week_of_year,
                MIN(dt.full_date) AS week_start,
                SUM(fo.net_amount) AS weekly_revenue
            FROM fact_orders fo
            JOIN dim_time dt ON fo.time_id = dt.time_id
            WHERE fo.order_status NOT IN ('cancelled', 'returned')
            GROUP BY dt.year, dt.week_of_year
        )
        SELECT
            year,
            week_of_year,
            week_start,
            weekly_revenue,
            LAG(weekly_revenue) OVER (ORDER BY year, week_of_year) AS prev_week_revenue,
            ROUND(
                (weekly_revenue - LAG(weekly_revenue) OVER (ORDER BY year, week_of_year))
                * 100.0 / NULLIF(LAG(weekly_revenue) OVER (ORDER BY year, week_of_year), 0),
                2
            ) AS wow_growth_pct
        FROM weekly
        ORDER BY year, week_of_year
        """
        return self.run_query(sql)

    def monthly_summary(self):
        sql = """
        SELECT
            dt.year,
            dt.month,
            dt.month_name,
            COUNT(DISTINCT fo.order_id) AS order_count,
            SUM(fo.net_amount) AS net_revenue,
            SUM(fo.discount_amount) AS total_discounts
        FROM fact_orders fo
        JOIN dim_time dt ON fo.time_id = dt.time_id
        WHERE fo.order_status NOT IN ('cancelled', 'returned')
        GROUP BY dt.year, dt.month, dt.month_name
        ORDER BY dt.year, dt.month
        """
        return self.run_query(sql)

    def run(self):
        logger.info("Running Daily Sales analytics...")
        self.print_results("Daily Revenue (last 30 days)", self.daily_revenue())
        self.print_results("Sales by Category", self.sales_by_category())
        self.print_results("Week-over-Week Growth", self.week_over_week())
        self.print_results("Monthly Summary", self.monthly_summary())
