-- V001: Create schema and all tables
-- E-Commerce Data Warehouse Star Schema

BEGIN;

-- ============================================================
-- Dimension Tables
-- ============================================================

CREATE TABLE dim_time (
    time_id          INTEGER PRIMARY KEY,
    full_date        DATE NOT NULL UNIQUE,
    year             SMALLINT NOT NULL,
    quarter          SMALLINT NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month            SMALLINT NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name       VARCHAR(10) NOT NULL,
    day_of_month     SMALLINT NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_week      SMALLINT NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    day_name         VARCHAR(10) NOT NULL,
    week_of_year     SMALLINT NOT NULL CHECK (week_of_year BETWEEN 1 AND 53),
    is_weekend       BOOLEAN NOT NULL DEFAULT false,
    is_holiday       BOOLEAN NOT NULL DEFAULT false,
    fiscal_year      SMALLINT NOT NULL,
    fiscal_quarter   SMALLINT NOT NULL CHECK (fiscal_quarter BETWEEN 1 AND 4)
);


CREATE TABLE dim_category (
    category_sk          BIGSERIAL PRIMARY KEY,
    category_bk          INTEGER NOT NULL,
    category_name        VARCHAR(100) NOT NULL,
    parent_category_sk   BIGINT REFERENCES dim_category(category_sk),
    level                SMALLINT NOT NULL DEFAULT 0 CHECK (level >= 0),
    path                 VARCHAR(500),
    created_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE dim_supplier (
    supplier_sk     BIGSERIAL PRIMARY KEY,
    supplier_bk     INTEGER NOT NULL,
    supplier_name   VARCHAR(200) NOT NULL,
    contact_name    VARCHAR(100),
    contact_email   VARCHAR(150),
    contact_phone   VARCHAR(30),
    address_line1   VARCHAR(200),
    city            VARCHAR(100),
    state           VARCHAR(50),
    postal_code     VARCHAR(20),
    country         VARCHAR(100),
    rating          SMALLINT DEFAULT 3 CHECK (rating BETWEEN 1 AND 5),
    is_active       BOOLEAN NOT NULL DEFAULT true,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE dim_product (
    product_sk      BIGSERIAL PRIMARY KEY,
    product_bk      INTEGER NOT NULL,
    product_name    VARCHAR(250) NOT NULL,
    description     TEXT,
    sku             VARCHAR(50) NOT NULL,
    category_sk     BIGINT NOT NULL REFERENCES dim_category(category_sk),
    supplier_sk     BIGINT NOT NULL REFERENCES dim_supplier(supplier_sk),
    unit_price      DECIMAL(12, 2) NOT NULL,
    unit_cost       DECIMAL(12, 2) NOT NULL,
    margin_pct      DECIMAL(5, 2),
    weight_kg       DECIMAL(8, 3),
    is_active       BOOLEAN NOT NULL DEFAULT true,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE dim_customer (
    customer_sk     BIGSERIAL PRIMARY KEY,
    customer_bk     INTEGER NOT NULL,
    first_name      VARCHAR(100),
    last_name       VARCHAR(100),
    email           VARCHAR(200),
    phone           VARCHAR(30),
    address_line1   VARCHAR(200),
    city            VARCHAR(100),
    state           VARCHAR(50),
    postal_code     VARCHAR(20),
    country         VARCHAR(100),
    segment         VARCHAR(30),
    loyalty_tier    VARCHAR(20) DEFAULT 'bronze',
    valid_from      TIMESTAMP NOT NULL,
    valid_to        TIMESTAMP,
    is_current      BOOLEAN NOT NULL DEFAULT true,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- Fact Tables
-- ============================================================

CREATE TABLE fact_orders (
    order_line_sk    BIGSERIAL PRIMARY KEY,
    time_id          INTEGER NOT NULL REFERENCES dim_time(time_id),
    customer_sk      BIGINT NOT NULL REFERENCES dim_customer(customer_sk),
    product_sk       BIGINT NOT NULL REFERENCES dim_product(product_sk),
    order_id         INTEGER NOT NULL,
    order_number     VARCHAR(30) NOT NULL,
    line_number      SMALLINT NOT NULL,
    quantity_ordered INTEGER NOT NULL CHECK (quantity_ordered > 0),
    unit_price       DECIMAL(12, 2) NOT NULL,
    discount_pct     DECIMAL(5, 2) DEFAULT 0,
    discount_amount  DECIMAL(12, 2) DEFAULT 0,
    gross_amount     DECIMAL(12, 2) NOT NULL,
    net_amount       DECIMAL(12, 2) NOT NULL,
    order_status     VARCHAR(20) NOT NULL,
    payment_method   VARCHAR(30),
    shipping_method  VARCHAR(30),
    created_at       TIMESTAMP,
    etl_loaded_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE fact_inventory (
    inventory_sk             BIGSERIAL PRIMARY KEY,
    time_id                  INTEGER NOT NULL REFERENCES dim_time(time_id),
    product_sk               BIGINT NOT NULL REFERENCES dim_product(product_sk),
    warehouse_code           VARCHAR(20) NOT NULL,
    quantity_on_hand         INTEGER NOT NULL,
    quantity_available       INTEGER NOT NULL,
    quantity_reserved        INTEGER DEFAULT 0,
    reorder_point            INTEGER NOT NULL,
    reorder_quantity         INTEGER NOT NULL,
    unit_cost                DECIMAL(12, 2) NOT NULL,
    total_value              DECIMAL(14, 2) NOT NULL,
    days_since_last_restock  SMALLINT,
    etl_loaded_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- Migration tracking
-- ============================================================

CREATE TABLE IF NOT EXISTS _migrations (
    filename     VARCHAR(255) PRIMARY KEY,
    applied_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO _migrations (filename) VALUES ('V001__create_schema.sql');

COMMIT;
