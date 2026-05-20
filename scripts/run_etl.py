"""Run the ETL pipeline."""
import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import Settings
from src.pipeline.orchestrator import ETLPipeline


def main():
    parser = argparse.ArgumentParser(description="E-Commerce Data Warehouse ETL")
    parser.add_argument(
        "--steps", default="all",
        help="Pipeline steps: all, extract, transform, load (comma-separated)"
    )
    parser.add_argument(
        "--log-level", default=None,
        help="Override log level (DEBUG, INFO, WARNING, ERROR)"
    )
    args = parser.parse_args()

    settings = Settings()

    log_level = (args.log_level or settings.log_level).upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    logger = logging.getLogger("etl")

    logger.info("Starting ETL with steps=%s", args.steps)

    steps = [s.strip() for s in args.steps.split(",")]
    pipeline = ETLPipeline(settings)
    pipeline.run(steps)


if __name__ == "__main__":
    main()
