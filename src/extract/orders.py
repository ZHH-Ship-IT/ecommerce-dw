import logging
import random
from datetime import datetime, timedelta

from .base import AbstractFakerGenerator

logger = logging.getLogger(__name__)

ORDER_STATUSES = ["pending", "processing", "shipped", "delivered", "cancelled", "returned"]
STATUS_WEIGHTS = [0.05, 0.10, 0.10, 0.70, 0.03, 0.02]
PAYMENT_METHODS = ["credit_card", "debit_card", "paypal", "bank_transfer", "gift_card"]
PAYMENT_WEIGHTS = [0.45, 0.25, 0.18, 0.07, 0.05]
SHIPPING_METHODS = ["standard", "express", "overnight", "pickup"]
SHIPPING_WEIGHTS = [0.55, 0.25, 0.10, 0.10]


class OrderLineGenerator:
    """Generates line items for a given order."""

    @staticmethod
    def generate(order: dict, products: list[dict], line_number: int) -> dict:
        product = random.choice(products)
        quantity = max(1, int(random.expovariate(0.5)))  # mean ~2
        quantity = min(quantity, 10)
        # Slight price variance from product base price
        base_price = float(product["unit_price"])
        price_variance = base_price * random.uniform(-0.05, 0.05)
        unit_price = round(base_price + price_variance, 2)
        discount_pct = round(random.choices(
            [0, 5, 10, 15, 20, 25],
            weights=[0.70, 0.10, 0.10, 0.05, 0.03, 0.02],
            k=1,
        )[0], 2)
        gross_amount = round(quantity * unit_price, 2)
        discount_amount = round(gross_amount * discount_pct / 100, 2)
        net_amount = round(gross_amount - discount_amount, 2)

        return {
            "order_id": order["order_id"],
            "order_number": order["order_number"],
            "order_status": order["order_status"],
            "payment_method": order["payment_method"],
            "shipping_method": order["shipping_method"],
            "customer_bk": order["customer_bk"],
            "created_at": order["created_at"],
            "line_number": line_number,
            "product_bk": product["product_bk"],
            "quantity_ordered": quantity,
            "unit_price": unit_price,
            "discount_pct": discount_pct,
            "discount_amount": discount_amount,
            "gross_amount": gross_amount,
            "net_amount": net_amount,
        }


class OrderGenerator(AbstractFakerGenerator):
    """Generates orders and associated line items across a date range."""

    def __init__(self, customers: list[dict], products: list[dict],
                 date_start: str, date_end: str, orders_min: int, orders_max: int,
                 seed: int, batch_size: int = 10000):
        super().__init__(seed=seed, batch_size=batch_size)
        self.customers = customers
        self.products = products
        self.date_start = datetime.strptime(date_start, "%Y-%m-%d")
        self.date_end = datetime.strptime(date_end, "%Y-%m-%d")
        self.orders_min = orders_min
        self.orders_max = orders_max
        self._order_id_counter = 0

    def _next_order_id(self) -> int:
        self._order_id_counter += 1
        return self._order_id_counter

    def _make_order(self, order_date: datetime, customer: dict) -> dict:
        order_id = self._next_order_id()
        order_time = order_date + timedelta(
            hours=random.randint(8, 22),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59),
        )
        return {
            "order_id": order_id,
            "order_number": f"ORD-{order_date.year}-{order_id:07d}",
            "customer_bk": customer["customer_bk"],
            "order_status": random.choices(ORDER_STATUSES, weights=STATUS_WEIGHTS, k=1)[0],
            "payment_method": random.choices(PAYMENT_METHODS, weights=PAYMENT_WEIGHTS, k=1)[0],
            "shipping_method": random.choices(SHIPPING_METHODS, weights=SHIPPING_WEIGHTS, k=1)[0],
            "created_at": order_time.strftime("%Y-%m-%d %H:%M:%S"),
        }

    def generate(self) -> tuple[list[dict], list[dict]]:
        if not self.customers:
            raise ValueError("No customers available — run CustomerGenerator first")
        if not self.products:
            raise ValueError("No products available — run ProductGenerator first")

        orders = []
        line_items = []

        total_days = (self.date_end - self.date_start).days
        logger.info("Generating orders for %d days (%s to %s)",
                     total_days, self.date_start.date(), self.date_end.date())

        for day_offset in range(total_days + 1):
            order_date = self.date_start + timedelta(days=day_offset)
            days_orders = random.randint(self.orders_min, self.orders_max)

            for _ in range(days_orders):
                customer = random.choice(self.customers)
                order = self._make_order(order_date, customer)
                orders.append(order)

                num_lines = random.choices(
                    [1, 2, 3, 4, 5, 6],
                    weights=[0.25, 0.30, 0.20, 0.12, 0.08, 0.05],
                    k=1,
                )[0]
                for line_num in range(1, num_lines + 1):
                    line_items.append(
                        OrderLineGenerator.generate(order, self.products, line_num)
                    )

        logger.info("Generated %d orders with %d line items", len(orders), len(line_items))
        return orders, line_items
