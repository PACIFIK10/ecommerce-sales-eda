"""Project-wide paths and shared constants."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

# Input / cache
DATA_DIR = BASE_DIR / "data"
RAW_DATA = DATA_DIR / "raw" / "Online Retail.xlsx"
PROCESSED_DIR = DATA_DIR / "processed"
SALES_CACHE = PROCESSED_DIR / "sales_clean.csv"
RFM_CACHE = PROCESSED_DIR / "customers_rfm.csv"

# Outputs
REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"
CLEANING_REPORT = REPORTS_DIR / "data_cleaning_report.json"
METRICS_JSON = REPORTS_DIR / "key_metrics.json"

WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

SEGMENT_ORDER = [
    "Champions",
    "Loyal Customers",
    "New / Promising",
    "Big Spenders - Cooling",
    "Needs Attention",
    "At Risk",
    "Lost / Hibernating",
]


def ensure_dirs() -> None:
    """Create every output directory the pipeline writes to."""
    for folder in (PROCESSED_DIR, FIGURES_DIR, TABLES_DIR):
        folder.mkdir(parents=True, exist_ok=True)
