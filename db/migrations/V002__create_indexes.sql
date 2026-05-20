-- V002: Performance indexes

BEGIN;

-- dim_time lookups
CREATE INDEX IF NOT EXISTS idx_dim_time_full_date ON dim_time(full_date);
CREATE INDEX IF NOT EXISTS idx_dim_time_year_quarter ON dim_time(year, quarter);

-- dim_category unique business key + hierarchy
CREATE UNIQUE INDEX IF NOT EXISTS idx_dim_category_bk ON dim_category(category_bk);
CREATE INDEX IF NOT EXISTS idx_dim_category_parent ON dim_category(parent_category_sk);

-- dim_supplier unique business key
CREATE UNIQUE INDEX IF NOT EXISTS idx_dim_supplier_bk ON dim_supplier(supplier_bk);

-- dim_product lookups and FKs
CREATE UNIQUE INDEX IF NOT EXISTS idx_dim_product_bk ON dim_product(product_bk);
CREATE UNIQUE INDEX IF NOT EXISTS idx_dim_product_sku ON dim_product(sku);
CREATE INDEX IF NOT EXISTS idx_dim_product_category ON dim_product(category_sk);
CREATE INDEX IF NOT EXISTS idx_dim_product_supplier ON dim_product(supplier_sk);

-- dim_customer SCD Type 2: enforce one active row per business key
CREATE UNIQUE INDEX IF NOT EXISTS idx_dim_customer_current
    ON dim_customer(customer_bk) WHERE is_current = true;
CREATE INDEX IF NOT EXISTS idx_dim_customer_bk ON dim_customer(customer_bk);

-- fact_orders: FK lookups and date range scans
CREATE INDEX IF NOT EXISTS idx_fact_orders_time ON fact_orders(time_id);
CREATE INDEX IF NOT EXISTS idx_fact_orders_customer ON fact_orders(customer_sk);
CREATE INDEX IF NOT EXISTS idx_fact_orders_product ON fact_orders(product_sk);
CREATE INDEX IF NOT EXISTS idx_fact_orders_order_id ON fact_orders(order_id);
CREATE INDEX IF NOT EXISTS idx_fact_orders_status ON fact_orders(order_status);

-- fact_inventory: composite unique + FK lookups
CREATE UNIQUE INDEX IF NOT EXISTS idx_fact_inventory_snapshot
    ON fact_inventory(time_id, product_sk, warehouse_code);
CREATE INDEX IF NOT EXISTS idx_fact_inventory_product ON fact_inventory(product_sk);

INSERT INTO _migrations (filename) VALUES ('V002__create_indexes.sql');

COMMIT;
