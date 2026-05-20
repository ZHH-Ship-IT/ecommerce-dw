"""Run all analytics queries."""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import Settings
from db.connection import get_engine
from analytics.runner import run_all_analytics


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    settings = Settings()
    engine = get_engine(settings.db)
    run_all_analytics(engine)


if __name__ == "__main__":
    main()
