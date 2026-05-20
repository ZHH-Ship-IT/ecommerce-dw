from datetime import datetime, timedelta

from src.extract.customers import CustomerGenerator
from src.extract.products import CategoryGenerator, SupplierGenerator, ProductGenerator
from src.extract.orders import OrderGenerator
from src.extract.inventory import InventorySnapshotGenerator


class TestCustomerGenerator:
    def test_count(self, settings):
        gen = CustomerGenerator(
            num_customers=10,
            seed=42,
            date_start="2024-01-01",
            date_end="2024-01-31",
        )
        result = gen.generate()
        assert len(result) == 10

    def test_unique_emails(self, raw_customers):
        emails = [c["email"] for c in raw_customers]
        assert len(emails) == len(set(emails))

    def test_all_have_business_key(self, raw_customers):
        for i, c in enumerate(raw_customers, start=1):
            assert c["customer_bk"] == i

    def test_valid_segment(self, raw_customers):
        valid = {"retail", "wholesale", "VIP"}
        for c in raw_customers:
            assert c["segment"] in valid

    def test_valid_loyalty_tier(self, raw_customers):
        valid = {"bronze", "silver", "gold", "platinum"}
        for c in raw_customers:
            assert c["loyalty_tier"] in valid


class TestCategoryGenerator:
    def test_generates_hierarchy(self, raw_categories):
        assert len(raw_categories) > 0
        levels = {c["level"] for c in raw_categories}
        assert 0 in levels
        assert max(levels) == 2

    def test_all_have_names(self, raw_categories):
        for c in raw_categories:
            assert c["category_name"]
            assert c["category_bk"] > 0

    def test_leaf_categories_have_parent(self, raw_categories):
        leaves = [c for c in raw_categories if c["level"] == 2]
        assert len(leaves) > 0
        for leaf in leaves:
            assert leaf["parent_category_bk"] is not None


class TestProductGenerator:
    def test_count(self, raw_products, settings):
        assert len(raw_products) == settings.etl.num_products

    def test_unique_sku(self, raw_products):
        skus = [p["sku"] for p in raw_products]
        assert len(skus) == len(set(skus))

    def test_price_above_cost(self, raw_products):
        for p in raw_products:
            assert p["unit_price"] > p["unit_cost"] > 0

    def test_valid_category_reference(self, raw_products, raw_categories):
        cat_bks = {c["category_bk"] for c in raw_categories if c["level"] == 2}
        for p in raw_products:
            assert p["category_bk"] in cat_bks


class TestOrderGenerator:
    def test_returns_tuple(self, raw_orders_and_lines):
        orders, line_items = raw_orders_and_lines
        assert isinstance(orders, list)
        assert isinstance(line_items, list)
        assert len(orders) > 0
        assert len(line_items) > 0

    def test_date_range(self, raw_orders_and_lines, settings):
        orders, _ = raw_orders_and_lines
        start = datetime.strptime(settings.etl.date_start, "%Y-%m-%d")
        end = datetime.strptime(settings.etl.date_end, "%Y-%m-%d")
        for o in orders:
            order_dt = datetime.strptime(o["created_at"], "%Y-%m-%d %H:%M:%S")
            assert start <= order_dt <= end + timedelta(days=1)

    def test_all_orders_have_line_items(self, raw_orders_and_lines):
        orders, line_items = raw_orders_and_lines
        order_ids_with_lines = {li["order_id"] for li in line_items}
        for o in orders:
            assert o["order_id"] in order_ids_with_lines

    def test_positive_quantities(self, raw_orders_and_lines):
        _, line_items = raw_orders_and_lines
        for li in line_items:
            assert li["quantity_ordered"] > 0

    def test_financial_calculations(self, raw_orders_and_lines):
        _, line_items = raw_orders_and_lines
        for li in line_items:
            expected_gross = round(li["quantity_ordered"] * li["unit_price"], 2)
            assert li["gross_amount"] == expected_gross, \
                f"gross_amount {li['gross_amount']} != {expected_gross}"
            expected_discount = round(expected_gross * li["discount_pct"] / 100, 2)
            assert li["discount_amount"] == expected_discount
            assert li["net_amount"] == round(li["gross_amount"] - li["discount_amount"], 2)


class TestInventoryGenerator:
    def test_covers_all_combinations(self, raw_inventory, settings, raw_products):
        expected_rows = len(raw_products) * settings.etl.num_warehouses * 7  # 7 days
        assert len(raw_inventory) == expected_rows

    def test_non_negative_quantities(self, raw_inventory):
        for inv in raw_inventory:
            assert inv["quantity_on_hand"] >= 0
            assert inv["quantity_available"] >= 0
            assert inv["quantity_reserved"] >= 0
