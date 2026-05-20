import os
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import Settings, DatabaseConfig, ETLConfig
from src.models.tables import Base
from src.extract.customers import CustomerGenerator
from src.extract.products import CategoryGenerator, SupplierGenerator, ProductGenerator
from src.extract.orders import OrderGenerator
from src.extract.inventory import InventorySnapshotGenerator


@pytest.fixture(scope="session")
def settings():
    """Settings tuned for fast tests."""
    return Settings(
        db=DatabaseConfig(
            host=os.getenv("TEST_DB_HOST", "localhost"),
            port=int(os.getenv("TEST_DB_PORT", "5432")),
            name=os.getenv("TEST_DB_NAME", "ecommerce_dw_test"),
            user=os.getenv("TEST_DB_USER", "postgres"),
            password=os.getenv("TEST_DB_PASSWORD", "postgres"),
            pool_size=2,
            pool_overflow=2,
        ),
        etl=ETLConfig(
            faker_seed=42,
            date_start="2024-01-01",
            date_end="2024-01-07",
            num_customers=10,
            num_suppliers=5,
            num_products=20,
            orders_per_day_min=5,
            orders_per_day_max=15,
            num_warehouses=2,
            batch_size=1000,
        ),
    )


@pytest.fixture(scope="session")
def engine(settings):
    """SQLAlchemy engine for test database."""
    try:
        eng = create_engine(
            f"postgresql+psycopg2://{settings.db.user}:{settings.db.password}"
            f"@{settings.db.host}:{settings.db.port}/{settings.db.name}",
            pool_size=2,
        )
        # Verify connection
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        # Fall back to SQLite for offline tests
        eng = create_engine("sqlite:///:memory:", echo=False)

    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def session(engine):
    """Per-test database session."""
    with Session(engine) as sess:
        yield sess


@pytest.fixture
def raw_categories(settings):
    gen = CategoryGenerator(seed=settings.etl.faker_seed)
    return gen.generate()


@pytest.fixture
def raw_suppliers(settings):
    gen = SupplierGenerator(
        num_suppliers=settings.etl.num_suppliers,
        seed=settings.etl.faker_seed,
    )
    return gen.generate()


@pytest.fixture
def raw_products(settings, raw_categories, raw_suppliers):
    gen = ProductGenerator(
        num_products=settings.etl.num_products,
        categories=raw_categories,
        suppliers=raw_suppliers,
        seed=settings.etl.faker_seed,
    )
    return gen.generate()


@pytest.fixture
def raw_customers(settings):
    gen = CustomerGenerator(
        num_customers=settings.etl.num_customers,
        seed=settings.etl.faker_seed,
        date_start=settings.etl.date_start,
        date_end=settings.etl.date_end,
    )
    return gen.generate()


@pytest.fixture
def raw_orders_and_lines(settings, raw_customers, raw_products):
    gen = OrderGenerator(
        customers=raw_customers,
        products=raw_products,
        date_start=settings.etl.date_start,
        date_end=settings.etl.date_end,
        orders_min=settings.etl.orders_per_day_min,
        orders_max=settings.etl.orders_per_day_max,
        seed=settings.etl.faker_seed,
    )
    return gen.generate()


@pytest.fixture
def raw_inventory(settings, raw_products):
    gen = InventorySnapshotGenerator(
        products=raw_products,
        date_start=settings.etl.date_start,
        date_end=settings.etl.date_end,
        num_warehouses=settings.etl.num_warehouses,
        seed=settings.etl.faker_seed,
    )
    return gen.generate()
