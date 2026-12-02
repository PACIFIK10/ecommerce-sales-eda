"""Aggregations that power the EDA story: trends, products, customers, behaviour."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


# --------------------------------------------------------------------------- #
# Trends
# --------------------------------------------------------------------------- #
def monthly_revenue(sales: pd.DataFrame) -> pd.DataFrame:
    """Revenue, orders and active customers per calendar month."""
    out = (
        sales.groupby("Month")
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Customers=("CustomerID", "nunique"),
        )
        .reset_index()
        .sort_values("Month")
    )
    out["Revenue"] = out["Revenue"].round(2)
    out["AvgOrderValue"] = (out["Revenue"] / out["Orders"]).round(2)
    return out


def revenue_by_weekday(sales: pd.DataFrame) -> pd.DataFrame:
    out = (
        sales.groupby("Weekday")
        .agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"))
        .reindex(config.WEEKDAY_ORDER)
        .reset_index()
    )
    out["Revenue"] = out["Revenue"].round(2)
    return out


def weekday_hour_matrix(sales: pd.DataFrame) -> pd.DataFrame:
    """Revenue heatmap data: rows = weekday, columns = hour of day."""
    pivot = sales.pivot_table(
        index="Weekday",
        columns="Hour",
        values="Revenue",
        aggfunc="sum",
        fill_value=0,
    )
    return pivot.reindex(config.WEEKDAY_ORDER).fillna(0).round(2)


# --------------------------------------------------------------------------- #
# Products
# --------------------------------------------------------------------------- #
# Postage, manual entries and accounting adjustments are not products.
NON_PRODUCT_CODES = {
    "DOT",  # dotcom postage
    "POST",  # postage
    "M",  # manual entries
    "B",  # bad debt adjustment
    "C2",  # carriage
    "AMAZONFEE",  # marketplace fee
    "BANK CHARGES",
    "S",  # samples
    "PADS",  # free pads
}


def top_products(
    sales: pd.DataFrame, by: str = "Revenue", n: int = 10
) -> pd.DataFrame:
    """Top real products (postage and adjustments excluded), by revenue or units."""
    df = sales[~sales["StockCode"].isin(NON_PRODUCT_CODES)]

    # Pick the most common description for each stock code so casing
    # variants do not split the same product into several rows.
    descriptions = (
        df.groupby(["StockCode", "Description"])
        .size()
        .rename("lines")
        .reset_index()
        .sort_values("lines")
        .drop_duplicates("StockCode", keep="last")
        .set_index("StockCode")["Description"]
    )

    prod = (
        df.groupby("StockCode")
        .agg(
            Revenue=("Revenue", "sum"),
            Units=("Quantity", "sum"),
            Orders=("InvoiceNo", "nunique"),
        )
        .reset_index()
    )
    prod["Description"] = prod["StockCode"].map(descriptions)
    prod["Revenue"] = prod["Revenue"].round(2)
    return (
        prod[["Description", "Revenue", "Units", "Orders"]]
        .sort_values(by, ascending=False)
        .head(n)
        .reset_index(drop=True)
    )


# --------------------------------------------------------------------------- #
# Geography
# --------------------------------------------------------------------------- #
def revenue_by_country(sales: pd.DataFrame, n: int | None = None) -> pd.DataFrame:
    out = (
        sales.groupby("Country")
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Customers=("CustomerID", "nunique"),
        )
        .reset_index()
    )
    out["Revenue"] = out["Revenue"].round(2)
    out["RevenueSharePct"] = (100 * out["Revenue"] / out["Revenue"].sum()).round(2)
    out = out.sort_values("Revenue", ascending=False).reset_index(drop=True)
    return out.head(n) if n is not None else out


# --------------------------------------------------------------------------- #
# Customers
# --------------------------------------------------------------------------- #
def segment_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    """Customer count and revenue contribution per RFM segment."""
    out = (
        rfm.groupby("Segment")
        .agg(
            Customers=("CustomerID", "count"),
            Revenue=("Monetary", "sum"),
            AvgMonetary=("Monetary", "mean"),
            AvgFrequency=("Frequency", "mean"),
            AvgRecency=("Recency", "mean"),
        )
        .reset_index()
    )
    out["CustomerSharePct"] = (100 * out["Customers"] / out["Customers"].sum()).round(2)
    out["RevenueSharePct"] = (100 * out["Revenue"] / out["Revenue"].sum()).round(2)
    for col in ("Revenue", "AvgMonetary", "AvgFrequency", "AvgRecency"):
        out[col] = out[col].round(2)
    order = {name: i for i, name in enumerate(config.SEGMENT_ORDER)}
    return out.sort_values("Segment", key=lambda s: s.map(order)).reset_index(drop=True)


def pareto_customers(rfm: pd.DataFrame, points: int = 101) -> pd.DataFrame:
    """Revenue concentration curve: cumulative share of revenue vs customers."""
    rev = rfm["Monetary"].sort_values(ascending=False).to_numpy()
    cumulative_revenue = np.cumsum(rev) / rev.sum()
    customer_share = np.arange(1, len(rev) + 1) / len(rev)
    sample = np.linspace(0, len(rev) - 1, min(points, len(rev))).astype(int)
    out = pd.DataFrame(
        {
            "CustomerSharePct": (100 * customer_share[sample]).round(2),
            "RevenueSharePct": (100 * cumulative_revenue[sample]).round(2),
        }
    )
    out.loc[len(out)] = {"CustomerSharePct": 0.0, "RevenueSharePct": 0.0}
    return out.sort_values("CustomerSharePct").reset_index(drop=True)


def purchase_frequency(rfm: pd.DataFrame) -> pd.Series:
    """How many customers placed 1, 2, 3 ... orders."""
    return rfm["Frequency"].value_counts().sort_index()


def basket_size(sales: pd.DataFrame) -> pd.Series:
    """Total units per invoice."""
    return sales.groupby("InvoiceNo")["Quantity"].sum()


# --------------------------------------------------------------------------- #
# Key metrics
# --------------------------------------------------------------------------- #
def key_metrics(
    sales: pd.DataFrame, rfm: pd.DataFrame, segments: pd.DataFrame
) -> dict:
    """Headline numbers used in the README and notebook."""
    guests = sales[sales["IsGuest"]]
    repeat = rfm[rfm["Frequency"] > 1]
    basket = basket_size(sales)

    top20_cut = max(1, int(round(len(rfm) * 0.2)))
    top20_share = (
        100
        * rfm["Monetary"].nlargest(top20_cut).sum()
        / rfm["Monetary"].sum()
    )

    monthly = monthly_revenue(sales)
    best_month = monthly.loc[monthly["Revenue"].idxmax()]
    best_country = revenue_by_country(sales, n=1).iloc[0]
    best_product = top_products(sales, by="Revenue", n=1).iloc[0]
    best_segment = segments.loc[segments["Revenue"].idxmax()]

    return {
        "date_min": str(sales["InvoiceDate"].min()),
        "date_max": str(sales["InvoiceDate"].max()),
        "revenue_total": round(float(sales["Revenue"].sum()), 2),
        "orders_total": int(sales["InvoiceNo"].nunique()),
        "customers_identified": int(rfm.shape[0]),
        "products_total": int(sales["Description"].nunique()),
        "countries_total": int(sales["Country"].nunique()),
        "avg_order_value": round(float(sales["Revenue"].sum() / sales["InvoiceNo"].nunique()), 2),
        "avg_units_per_order": round(float(basket.mean()), 2),
        "median_units_per_order": float(basket.median()),
        "guest_revenue_share_pct": round(100 * guests["Revenue"].sum() / sales["Revenue"].sum(), 2),
        "repeat_customer_share_pct": round(100 * len(repeat) / len(rfm), 2),
        "top20_customer_revenue_share_pct": round(float(top20_share), 2),
        "best_month": {
            "month": str(best_month["Month"]),
            "revenue": round(float(best_month["Revenue"]), 2),
        },
        "best_country": {
            "country": str(best_country["Country"]),
            "revenue": float(best_country["Revenue"]),
            "share_pct": float(best_country["RevenueSharePct"]),
        },
        "best_product": {
            "description": str(best_product["Description"]),
            "revenue": float(best_product["Revenue"]),
            "units": int(best_product["Units"]),
        },
        "largest_segment_by_revenue": {
            "segment": str(best_segment["Segment"]),
            "revenue_share_pct": float(best_segment["RevenueSharePct"]),
            "customer_share_pct": float(best_segment["CustomerSharePct"]),
        },
    }
