"""Load and clean the UCI Online Retail dataset.

The raw file contains 541,909 line items from a UK-based online gift
retailer between 01/12/2010 and 09/12/2011. Cleaning turns it into a tidy
sales table where every row is a real, completed sale.
"""

from __future__ import annotations

import pandas as pd

from . import config


def load_raw(path=None) -> pd.DataFrame:
    """Read the raw Excel workbook (slow, ~20 MB)."""
    path = path or config.RAW_DATA
    return pd.read_excel(path, dtype={"InvoiceNo": str, "StockCode": str})


def clean_sales(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return (clean_sales_df, cleaning_report).

    Cleaning rules:
    - drop rows missing invoice number, stock code or invoice date
    - drop cancelled invoices (numbers starting with "C")
    - keep only positive quantities and prices
    - drop exact duplicate line items
    - keep guests (missing CustomerID) for sales analysis; they are simply
      excluded later from customer-level analysis
    """
    report: dict = {
        "raw_rows": int(len(raw)),
        "raw_columns": list(raw.columns),
        "steps": [],
    }

    def log(step: str, before: int, after: int) -> None:
        report["steps"].append(
            {
                "step": step,
                "rows_before": int(before),
                "rows_removed": int(before - after),
                "rows_after": int(after),
            }
        )

    df = raw.copy()
    start = len(df)

    df = df.dropna(subset=["InvoiceNo", "StockCode", "InvoiceDate"])
    log("Drop rows missing invoice / stock code / date", start, len(df))
    start = len(df)

    df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()
    df = df[df["InvoiceNo"].ne("") & df["InvoiceNo"].ne("nan")]
    log("Drop blank invoice numbers", start, len(df))
    start = len(df)

    df = df[~df["InvoiceNo"].str.upper().str.startswith("C")]
    log("Remove cancelled invoices (C-prefixed)", start, len(df))
    start = len(df)

    df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]
    log("Keep positive quantity and unit price", start, len(df))
    start = len(df)

    df = df.drop_duplicates()
    log("Drop duplicate line items", start, len(df))

    df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()
    df["Description"] = (
        df["Description"].fillna("Unknown").astype(str).str.strip().replace("", "Unknown")
    )
    df["CustomerID"] = pd.to_numeric(df["CustomerID"], errors="coerce")
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    df["Revenue"] = (df["Quantity"] * df["UnitPrice"]).round(2)
    df["Month"] = df["InvoiceDate"].dt.to_period("M").astype(str)
    df["Weekday"] = df["InvoiceDate"].dt.day_name()
    df["Hour"] = df["InvoiceDate"].dt.hour
    df["IsGuest"] = df["CustomerID"].isna()

    df = df.reset_index(drop=True)

    report.update(
        {
            "clean_rows": int(len(df)),
            "rows_removed_total": int(len(raw) - len(df)),
            "rows_removed_pct": round(100 * (len(raw) - len(df)) / len(raw), 2),
            "date_min": str(df["InvoiceDate"].min()),
            "date_max": str(df["InvoiceDate"].max()),
            "missing_customer_id_pct": round(100 * df["IsGuest"].mean(), 2),
            "total_revenue": round(float(df["Revenue"].sum()), 2),
            "unique_invoices": int(df["InvoiceNo"].nunique()),
            "unique_customers": int(df["CustomerID"].nunique()),
            "unique_products": int(df["Description"].nunique()),
        }
    )
    return df, report


def build_rfm(sales: pd.DataFrame) -> pd.DataFrame:
    """Compute Recency / Frequency / Monetary scores and segments per customer.

    Recency is measured in days from the last invoice date in the dataset.
    Scores are 1-5 quintiles where 5 is always the best (most recent,
    most frequent, highest spend). Segments are rule-based on those scores.
    """
    cust = sales.dropna(subset=["CustomerID"]).copy()
    cust["CustomerID"] = cust["CustomerID"].astype(int)

    snapshot = cust["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)

    rfm = (
        cust.groupby("CustomerID")
        .agg(
            Recency=("InvoiceDate", lambda s: (snapshot - s.max()).days),
            Frequency=("InvoiceNo", "nunique"),
            Monetary=("Revenue", "sum"),
            Units=("Quantity", "sum"),
            FirstPurchase=("InvoiceDate", "min"),
            LastPurchase=("InvoiceDate", "max"),
            Country=("Country", lambda s: s.mode().iat[0]),
        )
        .reset_index()
    )
    rfm["Monetary"] = rfm["Monetary"].round(2)
    rfm["AvgOrderValue"] = (rfm["Monetary"] / rfm["Frequency"]).round(2)

    def quintile(series: pd.Series, ascending: bool) -> pd.Series:
        ranked = series.rank(method="first", ascending=ascending)
        return pd.qcut(ranked, 5, labels=[1, 2, 3, 4, 5]).astype(int)

    # Smaller recency is better, so rank in descending order.
    rfm["R_Score"] = quintile(rfm["Recency"], ascending=False)
    rfm["F_Score"] = quintile(rfm["Frequency"], ascending=True)
    rfm["M_Score"] = quintile(rfm["Monetary"], ascending=True)
    rfm["RFM_Score"] = (
        rfm["R_Score"].astype(str)
        + rfm["F_Score"].astype(str)
        + rfm["M_Score"].astype(str)
    )

    def assign_segment(r: int, f: int, m: int) -> str:
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"
        if r >= 3 and f >= 3 and m >= 3:
            return "Loyal Customers"
        if r >= 4 and f <= 2:
            return "New / Promising"
        if m >= 4 and r <= 3:
            return "Big Spenders - Cooling"
        if f >= 3 and r <= 2:
            return "At Risk"
        if r <= 2 and f <= 2 and m <= 2:
            return "Lost / Hibernating"
        return "Needs Attention"

    rfm["Segment"] = [
        assign_segment(r, f, m)
        for r, f, m in zip(rfm["R_Score"], rfm["F_Score"], rfm["M_Score"])
    ]
    return rfm
