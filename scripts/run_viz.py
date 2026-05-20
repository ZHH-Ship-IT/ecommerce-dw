"""Generate interactive HTML analytics report."""
import logging
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import Settings
from db.connection import get_engine
from visualization.report import generate_report


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    settings = Settings()
    engine = get_engine(settings.db)

    report_path = generate_report(engine)
    report_uri = report_path.resolve().as_uri()
    print(f"\nReport: {report_uri}")
    webbrowser.open(report_uri)


if __name__ == "__main__":
    main()
