import logging
from datetime import datetime, UTC

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from config.settings import Settings
from db.connection import get_engine, get_session
from src.extract.customers import CustomerGenerator
from src.extract.products import CategoryGenerator, SupplierGenerator, ProductGenerator
from src.extract.orders import OrderGenerator
from src.extract.inventory import InventorySnapshotGenerator
from src.transform.dim_time import build_time_dimension
from src.transform.dim_category import transform_categories
from src.transform.dim_supplier import transform_suppliers
from src.transform.dim_product import transform_products
from src.transform.dim_customer import transform_customers
from src.transform.fact_orders import transform_orders
from src.transform.fact_inventory import transform_inventory
from src.load.loader import BulkLoader

logger = logging.getLogger(__name__)


class ETLPipeline:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.engine: Engine | None = None
        self.session: Session | None = None
        self.loader: BulkLoader | None = None

    def run(self, steps: list[str] | str | None = None):
        """Execute the full ETL pipeline.

        Args:
            steps: One of 'all', 'extract', 'transform', 'load', or a list of step names.
                   None defaults to 'all'.
        """
        if isinstance(steps, str):
            steps = [steps]
        if steps is None or steps == ["all"]:
            steps = ["extract", "transform", "load"]

        self.engine = get_engine(self.settings.db)
        self.session = get_session(self.engine)
        self.loader = BulkLoader(self.engine, self.settings.etl.batch_size)

        etl_ts = datetime.now(UTC)
        etl_cfg = self.settings.etl

        raw: dict = {}

        # ── Extract ────────────────────────────────────────
        if "extract" in steps:
            logger.info("=" * 50)
            logger.info("PHASE: Extract")
            logger.info("=" * 50)

            logger.info("Generating categories...")
            raw["categories"] = CategoryGenerator(
                seed=etl_cfg.faker_seed
            ).generate()

            logger.info("Generating suppliers...")
            raw["suppliers"] = SupplierGenerator(
                num_suppliers=etl_cfg.num_suppliers,
                seed=etl_cfg.faker_seed,
            ).generate()

            logger.info("Generating products...")
            raw["products"] = ProductGenerator(
                num_products=etl_cfg.num_products,
                categories=raw["categories"],
                suppliers=raw["suppliers"],
                seed=etl_cfg.faker_seed,
            ).generate()

            logger.info("Generating customers...")
            raw["customers"] = CustomerGenerator(
                num_customers=etl_cfg.num_customers,
                seed=etl_cfg.faker_seed,
                date_start=etl_cfg.date_start,
                date_end=etl_cfg.date_end,
            ).generate()

            logger.info("Generating orders and line items...")
            raw["orders"], raw["line_items"] = OrderGenerator(
                customers=raw["customers"],
                products=raw["products"],
                date_start=etl_cfg.date_start,
                date_end=etl_cfg.date_end,
                orders_min=etl_cfg.orders_per_day_min,
                orders_max=etl_cfg.orders_per_day_max,
                seed=etl_cfg.faker_seed,
            ).generate()

            logger.info("Generating inventory snapshots...")
            raw["inventory"] = InventorySnapshotGenerator(
                products=raw["products"],
                date_start=etl_cfg.date_start,
                date_end=etl_cfg.date_end,
                num_warehouses=etl_cfg.num_warehouses,
                seed=etl_cfg.faker_seed,
            ).generate()

        # ── Transform ──────────────────────────────────────
        if "transform" in steps:
            logger.info("=" * 50)
            logger.info("PHASE: Transform")
            logger.info("=" * 50)

            logger.info("Building time dimension...")
            time_rows = build_time_dimension(etl_cfg.date_start, etl_cfg.date_end)
            raw["time"] = time_rows

            logger.info("Transforming categories...")
            cat_rows = transform_categories(raw.get("categories", []))
            raw["cat_transformed"] = cat_rows

            logger.info("Transforming suppliers...")
            sup_rows = transform_suppliers(raw.get("suppliers", []))
            raw["sup_transformed"] = sup_rows

            # Build FK lookup maps
            bk_to_sk = lambda rows, bk_key, sk_key: {
                r[bk_key]: r[sk_key] for r in rows
            }
            cat_map = bk_to_sk(cat_rows, "category_bk", "category_sk")
            sup_map = bk_to_sk(sup_rows, "supplier_bk", "supplier_sk")

            logger.info("Transforming products...")
            prod_rows = transform_products(
                raw.get("products", []), cat_map, sup_map
            )
            raw["prod_transformed"] = prod_rows

            logger.info("Transforming customers (SCD Type 2)...")
            cust_expire, cust_insert = transform_customers(
                raw.get("customers", []),
                self.session,
                etl_ts,
            )
            raw["cust_expire"] = cust_expire
            raw["cust_insert"] = cust_insert

            # Build customer map (use inserts since those are the current rows)
            # Actually we need the customer_sk from the insert rows for fact FK resolution
            # But load hasn't happened yet, so we need to track what the SKs will be.
            # For this pipeline, we serialize the customer_sk from transform output.
            # We need: customer_bk -> customer_sk for the CURRENT version.
            cust_map = {r["customer_bk"]: r["customer_sk"] for r in cust_insert}
            # For unchanged customers, they stay in DB as current. We need their SKs too.
            # We must query the DB for unchanged current customer SKs.
            if raw.get("customers"):
                from src.models.tables import DimCustomer
                unchanged_bks = {
                    c["customer_bk"] for c in raw["customers"]
                } - set(cust_map.keys())
                if unchanged_bks:
                    existing = self.session.query(
                        DimCustomer.customer_bk, DimCustomer.customer_sk
                    ).filter(
                        DimCustomer.customer_bk.in_(unchanged_bks),
                        DimCustomer.is_current == True,
                    ).all()
                    for bk, sk in existing:
                        cust_map[bk] = sk

            prod_map = bk_to_sk(prod_rows, "product_bk", "product_sk")
            time_map = {str(r["full_date"]): r["time_id"] for r in time_rows}

            logger.info("Transforming fact orders...")
            fact_order_rows = transform_orders(
                raw.get("orders", []),
                raw.get("line_items", []),
                time_map,
                cust_map,
                prod_map,
            )
            raw["fact_orders"] = fact_order_rows

            logger.info("Transforming fact inventory...")
            fact_inv_rows = transform_inventory(
                raw.get("inventory", []),
                time_map,
                prod_map,
            )
            raw["fact_inventory"] = fact_inv_rows

        # ── Load ───────────────────────────────────────────
        if "load" in steps:
            logger.info("=" * 50)
            logger.info("PHASE: Load")
            logger.info("=" * 50)

            # Order matters for FK integrity
            logger.info("(1/7) Loading dim_time...")
            self.loader.load_dim_time(raw.get("time", []))

            logger.info("(2/7) Loading dim_category...")
            self.loader.load_dim_category(raw.get("cat_transformed", []))

            logger.info("(3/7) Loading dim_supplier...")
            self.loader.load_dim_supplier(raw.get("sup_transformed", []))

            logger.info("(4/7) Loading dim_product...")
            self.loader.load_dim_product(raw.get("prod_transformed", []))

            logger.info("(5a/7) Expiring changed customer rows...")
            self.loader.load_dim_customer_expire(raw.get("cust_expire", []))

            logger.info("(5b/7) Inserting new customer rows...")
            self.loader.load_dim_customer_insert(raw.get("cust_insert", []))

            logger.info("(6/7) Loading fact_orders...")
            self.loader.load_fact_orders(raw.get("fact_orders", []))

            logger.info("(7/7) Loading fact_inventory...")
            self.loader.load_fact_inventory(raw.get("fact_inventory", []))

        logger.info("=" * 50)
        logger.info("ETL Pipeline complete.")
        logger.info("=" * 50)

        if self.session:
            self.session.close()
