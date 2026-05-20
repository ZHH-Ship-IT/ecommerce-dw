import logging

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine
from tabulate import tabulate

logger = logging.getLogger(__name__)


class AnalyticsBase:
    def __init__(self, engine: Engine):
        self.engine = engine

    def run_query(self, sql: str, params: dict | None = None) -> pd.DataFrame:
        with self.engine.connect() as conn:
            result = conn.execute(text(sql), params or {})
            if result.returns_rows:
                return pd.DataFrame(result.fetchall(), columns=list(result.keys()))
            return pd.DataFrame()

    @staticmethod
    def print_results(title: str, df: pd.DataFrame):
        print(f"\n{'─' * 70}")
        print(f"  {title}")
        print(f"{'─' * 70}")
        if df.empty:
            print("  (no results)")
        else:
            print(tabulate(df, headers="keys", tablefmt="psql", floatfmt=".2f",
                          showindex=False))
        print()
