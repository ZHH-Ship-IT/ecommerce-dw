"""End-to-end integration test: extract → transform → load → query."""
import pytest
from datetime import datetime
from sqlalchemy import text

from src.pipeline.orchestrator import ETLPipeline
from analytics.runner import run_all_analytics


@pytest.mark.skip(reason="Requires running PostgreSQL instance — run manually with test DB")
def test_full_pipeline_end_to_end(settings):
    """Run the full ETL pipeline and verify row counts."""
    pipeline = ETLPipeline(settings)
    pipeline.run(steps=["extract", "transform", "load"])

    with pipeline.engine.connect() as conn:
        # Verify dimension counts
        dim_counts = {
            "dim_time": conn.execute(text("SELECT COUNT(*) FROM dim_time")).scalar(),
            "dim_customer": conn.execute(text(
                "SELECT COUNT(*) FROM dim_customer WHERE is_current = true"
            )).scalar(),
            "dim_product": conn.execute(text("SELECT COUNT(*) FROM dim_product")).scalar(),
            "dim_supplier": conn.execute(text("SELECT COUNT(*) FROM dim_supplier")).scalar(),
        }

        assert dim_counts["dim_time"] == 366  # full year 2024 (leap year)
        assert dim_counts["dim_customer"] == settings.etl.num_customers
        assert dim_counts["dim_product"] == settings.etl.num_products
        assert dim_counts["dim_supplier"] == settings.etl.num_suppliers

        # Facts should have rows
        fact_orders_count = conn.execute(text("SELECT COUNT(*) FROM fact_orders")).scalar()
        fact_inv_count = conn.execute(text("SELECT COUNT(*) FROM fact_inventory")).scalar()
        assert fact_orders_count > 0
        assert fact_inv_count > 0

        # FK integrity: no orphan fact rows
        orphan_orders = conn.execute(text("""
            SELECT COUNT(*) FROM fact_orders fo
            LEFT JOIN dim_time dt ON fo.time_id = dt.time_id
            WHERE dt.time_id IS NULL
        """)).scalar()
        assert orphan_orders == 0

        orphan_inventory = conn.execute(text("""
            SELECT COUNT(*) FROM fact_inventory fi
            LEFT JOIN dim_time dt ON fi.time_id = dt.time_id
            WHERE dt.time_id IS NULL
        """)).scalar()
        assert orphan_inventory == 0

        # All current customers have valid SCD attributes
        current_cust = conn.execute(text("SELECT COUNT(*) FROM dim_customer WHERE is_current = true")).scalar()
        valid_cust = conn.execute(text(
            "SELECT COUNT(*) FROM dim_customer WHERE is_current = true AND valid_to IS NULL"
        )).scalar()
        assert current_cust == valid_cust

    # Run analytics — should not crash
    run_all_analytics(pipeline.engine)

    # Second run — test idempotency
    pipeline.run(steps=["extract", "transform", "load"])

    with pipeline.engine.connect() as conn:
        # Fact order count should be doubled since we don't clear before insert
        # (Current design appends; this tests we don't crash on re-run)
        count2 = conn.execute(text("SELECT COUNT(*) FROM fact_orders")).scalar()
        assert count2 >= fact_orders_count

    print("End-to-end integration test passed.")
