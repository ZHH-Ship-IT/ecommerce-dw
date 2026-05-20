"""Smoke-test analytics queries — they should run without error and return DataFrames."""
import pytest

from analytics.daily_sales import DailySalesAnalytics
from analytics.customer_ltv import CustomerLtvAnalytics
from analytics.product_performance import ProductPerformanceAnalytics
from analytics.inventory_turnover import InventoryTurnoverAnalytics


@pytest.mark.parametrize("cls,method", [
    (DailySalesAnalytics, "daily_revenue"),
    (DailySalesAnalytics, "sales_by_category"),
    (DailySalesAnalytics, "week_over_week"),
    (DailySalesAnalytics, "monthly_summary"),
    (CustomerLtvAnalytics, "top_customers_ltv"),
    (CustomerLtvAnalytics, "segment_analysis"),
    (CustomerLtvAnalytics, "loyalty_distribution"),
    (ProductPerformanceAnalytics, "top_products"),
    (ProductPerformanceAnalytics, "margin_analysis"),
    (ProductPerformanceAnalytics, "category_contribution"),
    (ProductPerformanceAnalytics, "monthly_product_trend"),
    (InventoryTurnoverAnalytics, "turnover_ratio"),
    (InventoryTurnoverAnalytics, "stock_out_risk"),
    (InventoryTurnoverAnalytics, "warehouse_summary"),
    (InventoryTurnoverAnalytics, "slow_moving_products"),
])
def test_analytics_query_runs(engine, cls, method):
    """Each analytics query should run without exception and return a DataFrame."""
    import pandas as pd
    instance = cls(engine)
    result = getattr(instance, method)()
    assert isinstance(result, pd.DataFrame), \
        f"{cls.__name__}.{method}() did not return DataFrame"
