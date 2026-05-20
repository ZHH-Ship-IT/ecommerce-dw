import logging
from datetime import date, datetime, timedelta

logger = logging.getLogger(__name__)

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
DAY_NAMES = [
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday",
]


def _fiscal_year_month(d: date) -> tuple[int, int]:
    """Returns (fiscal_year, fiscal_quarter) for a given date.
    Fiscal year starts April 1 (Q1 = Apr-Jun)."""
    if d.month >= 4:
        fy = d.year
        fq = ((d.month - 4) // 3) + 1
    else:
        fy = d.year - 1
        fq = ((d.month + 8) // 3) + 1
    return fy, fq


def build_time_dimension(date_start: str, date_end: str) -> list[dict]:
    """Generate all rows for dim_time between date_start and date_end inclusive."""
    start = datetime.strptime(date_start, "%Y-%m-%d").date()
    end = datetime.strptime(date_end, "%Y-%m-%d").date()

    rows = []
    current = start
    while current <= end:
        time_id = int(current.strftime("%Y%m%d"))
        dow = current.weekday()  # 0=Monday
        fy, fq = _fiscal_year_month(current)

        rows.append({
            "time_id": time_id,
            "full_date": current,
            "year": current.year,
            "quarter": ((current.month - 1) // 3) + 1,
            "month": current.month,
            "month_name": MONTH_NAMES[current.month - 1],
            "day_of_month": current.day,
            "day_of_week": dow,
            "day_name": DAY_NAMES[dow],
            "week_of_year": current.isocalendar()[1],
            "is_weekend": dow >= 5,
            "is_holiday": False,
            "fiscal_year": fy,
            "fiscal_quarter": fq,
        })
        current += timedelta(days=1)

    logger.info("Built time dimension: %d rows (%s to %s)", len(rows), start, end)
    return rows
