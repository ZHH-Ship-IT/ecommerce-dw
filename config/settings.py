import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass
class DatabaseConfig:
    host: str = os.getenv("DB_HOST", "localhost")
    port: int = int(os.getenv("DB_PORT", "5432"))
    name: str = os.getenv("DB_NAME", "ecommerce_dw")
    user: str = os.getenv("DB_USER", "postgres")
    password: str = os.getenv("DB_PASSWORD", "postgres")
    pool_size: int = int(os.getenv("DB_POOL_SIZE", "10"))
    pool_overflow: int = int(os.getenv("DB_POOL_OVERFLOW", "5"))


@dataclass
class ETLConfig:
    faker_seed: int = int(os.getenv("FAKER_SEED", "42"))
    date_start: str = os.getenv("DATE_START", "2024-01-01")
    date_end: str = os.getenv("DATE_END", "2024-12-31")
    num_customers: int = int(os.getenv("NUM_CUSTOMERS", "500"))
    num_suppliers: int = int(os.getenv("NUM_SUPPLIERS", "20"))
    num_products: int = int(os.getenv("NUM_PRODUCTS", "200"))
    orders_per_day_min: int = int(os.getenv("ORDERS_PER_DAY_MIN", "50"))
    orders_per_day_max: int = int(os.getenv("ORDERS_PER_DAY_MAX", "200"))
    num_warehouses: int = int(os.getenv("NUM_WAREHOUSES", "3"))
    batch_size: int = int(os.getenv("BATCH_SIZE", "10000"))


@dataclass
class Settings:
    db: DatabaseConfig = field(default_factory=DatabaseConfig)
    etl: ETLConfig = field(default_factory=ETLConfig)
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
