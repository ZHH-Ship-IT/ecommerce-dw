"""Initialize the ecommerce_dw database and run migrations."""
import logging
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from config.settings import Settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def ensure_database_exists(db_config):
    """Create the database if it doesn't exist."""
    try:
        conn = psycopg2.connect(
            host=db_config.host,
            port=db_config.port,
            user=db_config.user,
            password=db_config.password,
            dbname="postgres",
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_config.name,))
        if cur.fetchone() is None:
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_config.name)))
            logger.info("Created database '%s'", db_config.name)
        else:
            logger.info("Database '%s' already exists", db_config.name)

        cur.close()
        conn.close()
    except Exception as e:
        logger.error("Failed to ensure database exists: %s", e)
        raise


def run_migrations(db_config):
    """Execute migration SQL files in order, tracking applied migrations."""
    migrations_dir = Path(__file__).resolve().parent.parent / "db" / "migrations"
    migration_files = sorted(
        f for f in os.listdir(migrations_dir) if f.endswith(".sql")
    )

    conn = psycopg2.connect(
        host=db_config.host,
        port=db_config.port,
        dbname=db_config.name,
        user=db_config.user,
        password=db_config.password,
    )

    try:
        # Ensure migration tracking table exists before checking it
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS _migrations (
                    filename     VARCHAR(255) PRIMARY KEY,
                    applied_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
        conn.commit()
        for filename in migration_files:
            with conn.cursor() as cur:
                # Check if already applied
                cur.execute(
                    "SELECT 1 FROM _migrations WHERE filename = %s", (filename,)
                )
                if cur.fetchone() is not None:
                    logger.info("Migration '%s' already applied, skipping", filename)
                    continue

                filepath = migrations_dir / filename
                sql_content = filepath.read_text(encoding="utf-8")
                cur.execute(sql_content)
                logger.info("Applied migration '%s'", filename)

        conn.commit()
        logger.info("All migrations applied successfully.")

        # Print table summary
        with conn.cursor() as cur:
            cur.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name;
            """)
            tables = [row[0] for row in cur.fetchall()]
            logger.info("Tables: %s", ", ".join(tables))

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main():
    settings = Settings()
    logger.info("Target database: %s:%s/%s",
                settings.db.host, settings.db.port, settings.db.name)

    ensure_database_exists(settings.db)
    run_migrations(settings.db)


if __name__ == "__main__":
    main()
