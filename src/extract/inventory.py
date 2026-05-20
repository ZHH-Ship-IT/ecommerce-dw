import logging
import random
from datetime import datetime, timedelta

from .base import AbstractFakerGenerator

logger = logging.getLogger(__name__)


class InventorySnapshotGenerator(AbstractFakerGenerator):
    """Generates daily inventory snapshots for each product × warehouse combination."""

    def __init__(self, products: list[dict], date_start: str, date_end: str,
                 num_warehouses: int, seed: int, batch_size: int = 10000):
        super().__init__(seed=seed, batch_size=batch_size)
        self.products = products
        self.date_start = datetime.strptime(date_start, "%Y-%m-%d")
        self.date_end = datetime.strptime(date_end, "%Y-%m-%d")
        self.num_warehouses = num_warehouses
        self.warehouse_codes = [f"WH-{i:02d}" for i in range(1, num_warehouses + 1)]

    def generate(self) -> list[dict]:
        if not self.products:
            raise ValueError("No products available — run ProductGenerator first")

        total_days = (self.date_end - self.date_start).days + 1
        logger.info("Generating inventory: %d products × %d warehouses × %d days",
                     len(self.products), self.num_warehouses, total_days)

        # Initialize base stock levels per product × warehouse
        base_stock: dict[tuple[int, str], float] = {}
        reorder_points: dict[int, int] = {}
        reorder_qties: dict[int, int] = {}
        last_restock: dict[tuple[int, str], int] = {}

        for product in self.products:
            pbk = product["product_bk"]
            reorder_points[pbk] = random.randint(50, 200)
            reorder_qties[pbk] = reorder_points[pbk] * random.randint(2, 4)
            for wh in self.warehouse_codes:
                base_stock[(pbk, wh)] = max(0, random.gauss(500, 200))
                last_restock[(pbk, wh)] = 0

        inventory_rows = []
        for day_offset in range(total_days):
            snapshot_date = self.date_start + timedelta(days=day_offset)
            date_str = snapshot_date.strftime("%Y-%m-%d")

            for product in self.products:
                pbk = product["product_bk"]
                for wh in self.warehouse_codes:
                    key = (pbk, wh)

                    # Check replenishment (10% chance per product-warehouse per day)
                    days_since = last_restock[key]
                    if random.random() < 0.10 and days_since > 3:
                        base_stock[key] += reorder_qties[pbk]
                        last_restock[key] = 0
                    else:
                        last_restock[key] += 1

                    # Natural demand: reduce stock by random daily sales
                    daily_demand = random.randint(0, int(reorder_points[pbk] * 0.15))
                    base_stock[key] = max(0, base_stock[key] - daily_demand)

                    qty_on_hand = int(base_stock[key])
                    qty_reserved = int(qty_on_hand * random.uniform(0, 0.30))
                    unit_cost = round(float(product["unit_cost"]) * random.uniform(0.98, 1.02), 2)
                    qty_available = qty_on_hand - qty_reserved

                    inventory_rows.append({
                        "snapshot_date": date_str,
                        "product_bk": pbk,
                        "warehouse_code": wh,
                        "quantity_on_hand": qty_on_hand,
                        "quantity_available": qty_available,
                        "quantity_reserved": qty_reserved,
                        "reorder_point": reorder_points[pbk],
                        "reorder_quantity": reorder_qties[pbk],
                        "unit_cost": unit_cost,
                        "total_value": round(qty_on_hand * unit_cost, 2),
                        "days_since_last_restock": last_restock[key],
                    })

        logger.info("Generated %d inventory snapshots", len(inventory_rows))
        return inventory_rows
