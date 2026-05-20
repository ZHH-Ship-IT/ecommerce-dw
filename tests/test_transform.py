import pytest
from datetime import datetime, UTC

from src.transform.dim_time import build_time_dimension
from src.transform.dim_category import transform_categories
from src.transform.dim_supplier import transform_suppliers
from src.transform.dim_product import transform_products
from src.transform.dim_customer import transform_customers
from src.transform.fact_orders import transform_orders
from src.transform.fact_inventory import transform_inventory
from src.models.tables import DimCustomer


class TestDimTime:
    def test_row_count(self):
        rows = build_time_dimension("2024-01-01", "2024-01-31")
        assert len(rows) == 31

    def test_time_id_format(self):
        rows = build_time_dimension("2024-01-01", "2024-01-01")
        assert rows[0]["time_id"] == 20240101

    def test_weekend_detection(self):
        rows = build_time_dimension("2024-01-06", "2024-01-07")  # Sat, Sun
        assert rows[0]["is_weekend"] is True
        assert rows[1]["is_weekend"] is True

    def test_weekday_detection(self):
        rows = build_time_dimension("2024-01-01", "2024-01-01")  # Monday
        assert rows[0]["is_weekend"] is False
        assert rows[0]["day_name"] == "Monday"

    def test_fiscal_year_april(self):
        rows = build_time_dimension("2024-04-01", "2024-04-01")
        assert rows[0]["fiscal_year"] == 2024
        assert rows[0]["fiscal_quarter"] == 1

    def test_fiscal_year_january(self):
        rows = build_time_dimension("2024-01-15", "2024-01-15")
        assert rows[0]["fiscal_year"] == 2023
        assert rows[0]["fiscal_quarter"] == 4


class TestDimCategory:
    def test_surrogate_keys(self, raw_categories):
        rows = transform_categories(raw_categories)
        assert len(rows) == len(raw_categories)
        sks = [r["category_sk"] for r in rows]
        assert sks == list(range(1, len(rows) + 1))

    def test_path_generation(self, raw_categories):
        rows = transform_categories(raw_categories)
        for r in rows:
            assert r["path"]
            assert r["category_name"] in r["path"]

    def test_parent_fk_resolution(self, raw_categories):
        rows = transform_categories(raw_categories)
        parent_map = {r["category_sk"]: r["category_bk"] for r in rows}
        for r in rows:
            if r["parent_category_sk"] is not None:
                assert r["parent_category_sk"] in parent_map


class TestDimSupplier:
    def test_deduplication(self, raw_suppliers):
        # Duplicate the first supplier
        raw_suppliers.append(raw_suppliers[0].copy())
        rows = transform_suppliers(raw_suppliers)
        assert len(rows) == len(raw_suppliers) - 1

    def test_surrogate_keys(self, raw_suppliers):
        rows = transform_suppliers(raw_suppliers)
        assert rows[0]["supplier_sk"] == 1


class TestDimProduct:
    def test_fk_mapping(self, raw_products, raw_categories, raw_suppliers):
        cat_rows = transform_categories(raw_categories)
        sup_rows = transform_suppliers(raw_suppliers)
        cat_map = {r["category_bk"]: r["category_sk"] for r in cat_rows}
        sup_map = {r["supplier_bk"]: r["supplier_sk"] for r in sup_rows}
        rows = transform_products(raw_products, cat_map, sup_map)
        assert len(rows) == len(raw_products)
        for r in rows:
            assert r["category_sk"] > 0
            assert r["supplier_sk"] > 0
            assert r["margin_pct"] >= 0

    def test_margin_calculation(self, raw_products, raw_categories, raw_suppliers):
        cat_rows = transform_categories(raw_categories)
        sup_rows = transform_suppliers(raw_suppliers)
        cat_map = {r["category_bk"]: r["category_sk"] for r in cat_rows}
        sup_map = {r["supplier_bk"]: r["supplier_sk"] for r in sup_rows}
        rows = transform_products(raw_products, cat_map, sup_map)
        for r, p in zip(rows, raw_products):
            expected = round((p["unit_price"] - p["unit_cost"]) / p["unit_price"] * 100, 2)
            assert r["margin_pct"] == expected


class TestDimCustomerSCD2:
    def test_new_customers_all_inserts(self, raw_customers, session):
        etl_ts = datetime.now(UTC)
        expire_rows, insert_rows = transform_customers(raw_customers, session, etl_ts)
        assert len(insert_rows) == len(raw_customers)
        assert len(expire_rows) == 0
        for r in insert_rows:
            assert r["is_current"] is True
            assert r["valid_to"] is None
            assert r["valid_from"] == etl_ts

    def test_changed_customer_triggers_expire(self, raw_customers, session):
        from src.models.tables import DimCustomer
        import copy

        etl_ts = datetime.now(UTC)
        # First run: insert all
        _, insert_rows = transform_customers(raw_customers, session, etl_ts)
        for r in insert_rows:
            db_row = DimCustomer(**r)
            session.add(db_row)
        session.commit()

        # Second run: mutate a customer
        raw2 = copy.deepcopy(raw_customers)
        raw2[0]["city"] = "Completely New City"
        raw2[1]["loyalty_tier"] = "platinum"

        expire_rows, insert_rows2 = transform_customers(raw2, session, etl_ts)
        assert len(expire_rows) == 2  # two changed
        assert len(insert_rows2) == 2  # two new versions
        for r in expire_rows:
            assert r["is_current"] is False
            assert r["valid_to"] == etl_ts

    def test_unchanged_customer_skipped(self, raw_customers, session):
        from src.models.tables import DimCustomer
        import copy

        etl_ts = datetime.now(UTC)
        _, insert_rows = transform_customers(raw_customers, session, etl_ts)
        for r in insert_rows:
            session.add(DimCustomer(**r))
        session.commit()

        # Second run with identical data
        raw2 = copy.deepcopy(raw_customers)
        expire_rows, insert_rows2 = transform_customers(raw2, session, etl_ts)
        assert len(expire_rows) == 0
        assert len(insert_rows2) == 0


class TestFactOrders:
    def test_row_counts(self, raw_orders_and_lines, raw_categories, raw_suppliers,
                        raw_products, raw_customers, session):
        orders, line_items = raw_orders_and_lines
        time_rows = build_time_dimension("2024-01-01", "2024-01-07")
        cat_rows = transform_categories(raw_categories)
        sup_rows = transform_suppliers(raw_suppliers)
        cat_map = {r["category_bk"]: r["category_sk"] for r in cat_rows}
        sup_map = {r["supplier_bk"]: r["supplier_sk"] for r in sup_rows}
        prod_rows = transform_products(raw_products, cat_map, sup_map)
        time_map = {str(r["full_date"]): r["time_id"] for r in time_rows}
        prod_map = {r["product_bk"]: r["product_sk"] for r in prod_rows}

        etl_ts = datetime.now(UTC)
        _, cust_insert = transform_customers(raw_customers, session, etl_ts)
        cust_map = {r["customer_bk"]: r["customer_sk"] for r in cust_insert}

        fact_rows = transform_orders(orders, line_items, time_map, cust_map, prod_map)
        assert len(fact_rows) == len(line_items)


class TestFactInventory:
    def test_row_count(self, raw_inventory, raw_products, raw_categories, raw_suppliers):
        time_rows = build_time_dimension("2024-01-01", "2024-01-07")
        time_map = {str(r["full_date"]): r["time_id"] for r in time_rows}
        cat_rows = transform_categories(raw_categories)
        sup_rows = transform_suppliers(raw_suppliers)
        cat_map = {r["category_bk"]: r["category_sk"] for r in cat_rows}
        sup_map = {r["supplier_bk"]: r["supplier_sk"] for r in sup_rows}
        prod_rows = transform_products(raw_products, cat_map, sup_map)
        prod_map = {r["product_bk"]: r["product_sk"] for r in prod_rows}

        fact_rows = transform_inventory(raw_inventory, time_map, prod_map)
        assert len(fact_rows) == len(raw_inventory)
