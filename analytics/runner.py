import logging

from sqlalchemy.engine import Engine

from .daily_sales import DailySalesAnalytics
from .customer_ltv import CustomerLtvAnalytics
from .product_performance import ProductPerformanceAnalytics
from .inventory_turnover import InventoryTurnoverAnalytics

logger = logging.getLogger(__name__)


def run_all_analytics(engine: Engine):
    analytics_modules = [
        ("DAILY SALES", DailySalesAnalytics(engine)),
        ("CUSTOMER LTV", CustomerLtvAnalytics(engine)),
        ("PRODUCT PERFORMANCE", ProductPerformanceAnalytics(engine)),
        ("INVENTORY TURNOVER", InventoryTurnoverAnalytics(engine)),
    ]

    for title, module in analytics_modules:
        print(f"\n{'=' * 70}")
        print(f"  {title}")
        print(f"{'=' * 70}")
        module.run()

    print(f"\n{'=' * 70}")
    print("  All analytics complete.")
    print(f"{'=' * 70}\n")
