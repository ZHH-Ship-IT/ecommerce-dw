from sqlalchemy import (
    Column, Integer, BigInteger, SmallInteger, String, Text, Date,
    Numeric, Boolean, TIMESTAMP, ForeignKey, CheckConstraint, Index
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class DimTime(Base):
    __tablename__ = "dim_time"

    time_id = Column(Integer, primary_key=True)
    full_date = Column(Date, nullable=False, unique=True)
    year = Column(SmallInteger, nullable=False)
    quarter = Column(SmallInteger, nullable=False)
    month = Column(SmallInteger, nullable=False)
    month_name = Column(String(10), nullable=False)
    day_of_month = Column(SmallInteger, nullable=False)
    day_of_week = Column(SmallInteger, nullable=False)
    day_name = Column(String(10), nullable=False)
    week_of_year = Column(SmallInteger, nullable=False)
    is_weekend = Column(Boolean, nullable=False, default=False)
    is_holiday = Column(Boolean, nullable=False, default=False)
    fiscal_year = Column(SmallInteger, nullable=False)
    fiscal_quarter = Column(SmallInteger, nullable=False)


class DimCategory(Base):
    __tablename__ = "dim_category"

    category_sk = Column(BigInteger, primary_key=True, autoincrement=True)
    category_bk = Column(Integer, nullable=False)
    category_name = Column(String(100), nullable=False)
    parent_category_sk = Column(BigInteger, ForeignKey("dim_category.category_sk"), nullable=True)
    level = Column(SmallInteger, nullable=False, default=0)
    path = Column(String(500))
    created_at = Column(TIMESTAMP, nullable=False)
    updated_at = Column(TIMESTAMP, nullable=False)

    __table_args__ = (
        CheckConstraint("level >= 0"),
    )


class DimSupplier(Base):
    __tablename__ = "dim_supplier"

    supplier_sk = Column(BigInteger, primary_key=True, autoincrement=True)
    supplier_bk = Column(Integer, nullable=False)
    supplier_name = Column(String(200), nullable=False)
    contact_name = Column(String(100))
    contact_email = Column(String(150))
    contact_phone = Column(String(30))
    address_line1 = Column(String(200))
    city = Column(String(100))
    state = Column(String(50))
    postal_code = Column(String(20))
    country = Column(String(100))
    rating = Column(SmallInteger, default=3)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(TIMESTAMP, nullable=False)
    updated_at = Column(TIMESTAMP, nullable=False)


class DimProduct(Base):
    __tablename__ = "dim_product"

    product_sk = Column(BigInteger, primary_key=True, autoincrement=True)
    product_bk = Column(Integer, nullable=False)
    product_name = Column(String(250), nullable=False)
    description = Column(Text)
    sku = Column(String(50), nullable=False)
    category_sk = Column(BigInteger, ForeignKey("dim_category.category_sk"), nullable=False)
    supplier_sk = Column(BigInteger, ForeignKey("dim_supplier.supplier_sk"), nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)
    margin_pct = Column(Numeric(5, 2))
    weight_kg = Column(Numeric(8, 3))
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(TIMESTAMP, nullable=False)
    updated_at = Column(TIMESTAMP, nullable=False)


class DimCustomer(Base):
    __tablename__ = "dim_customer"

    customer_sk = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_bk = Column(Integer, nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    email = Column(String(200))
    phone = Column(String(30))
    address_line1 = Column(String(200))
    city = Column(String(100))
    state = Column(String(50))
    postal_code = Column(String(20))
    country = Column(String(100))
    segment = Column(String(30))
    loyalty_tier = Column(String(20), default="bronze")
    valid_from = Column(TIMESTAMP, nullable=False)
    valid_to = Column(TIMESTAMP)
    is_current = Column(Boolean, nullable=False, default=True)
    created_at = Column(TIMESTAMP, nullable=False)


class FactOrder(Base):
    __tablename__ = "fact_orders"

    order_line_sk = Column(BigInteger, primary_key=True, autoincrement=True)
    time_id = Column(Integer, ForeignKey("dim_time.time_id"), nullable=False)
    customer_sk = Column(BigInteger, ForeignKey("dim_customer.customer_sk"), nullable=False)
    product_sk = Column(BigInteger, ForeignKey("dim_product.product_sk"), nullable=False)
    order_id = Column(Integer, nullable=False)
    order_number = Column(String(30), nullable=False)
    line_number = Column(SmallInteger, nullable=False)
    quantity_ordered = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    discount_pct = Column(Numeric(5, 2), default=0)
    discount_amount = Column(Numeric(12, 2), default=0)
    gross_amount = Column(Numeric(12, 2), nullable=False)
    net_amount = Column(Numeric(12, 2), nullable=False)
    order_status = Column(String(20), nullable=False)
    payment_method = Column(String(30))
    shipping_method = Column(String(30))
    created_at = Column(TIMESTAMP)
    etl_loaded_at = Column(TIMESTAMP, nullable=False)

    __table_args__ = (
        CheckConstraint("quantity_ordered > 0"),
    )


class FactInventory(Base):
    __tablename__ = "fact_inventory"

    inventory_sk = Column(BigInteger, primary_key=True, autoincrement=True)
    time_id = Column(Integer, ForeignKey("dim_time.time_id"), nullable=False)
    product_sk = Column(BigInteger, ForeignKey("dim_product.product_sk"), nullable=False)
    warehouse_code = Column(String(20), nullable=False)
    quantity_on_hand = Column(Integer, nullable=False)
    quantity_available = Column(Integer, nullable=False)
    quantity_reserved = Column(Integer, default=0)
    reorder_point = Column(Integer, nullable=False)
    reorder_quantity = Column(Integer, nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)
    total_value = Column(Numeric(14, 2), nullable=False)
    days_since_last_restock = Column(SmallInteger)
    etl_loaded_at = Column(TIMESTAMP, nullable=False)
