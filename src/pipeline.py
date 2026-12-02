"""End-to-end pipeline: clean -> analyse -> visualise -> report."""

from __future__ import annotations

import json
import time

import pandas as pd

from . import analysis, config, data_cleaning, visualization


def load_sales(force: bool = False) -> tuple[pd.DataFrame, dict | None]:
    """Load cleaned sales from cache, or clean the raw workbook if needed."""
    config.ensure_dirs()
    if config.SALES_CACHE.exists() and not force:
        sales = pd.read_csv(
            config.SALES_CACHE,
            parse_dates=["InvoiceDate"],
            dtype={"InvoiceNo": str, "StockCode": str},
        )
        report = None
        if config.CLEANING_REPORT.exists():
            report = json.loads(config.CLEANING_REPORT.read_text())
        return sales, report

    t0 = time.time()
    raw = data_cleaning.load_raw()
    sales, report = data_cleaning.clean_sales(raw)
    sales.to_csv(config.SALES_CACHE, index=False)
    config.CLEANING_REPORT.write_text(json.dumps(report, indent=2))
    print(f"Cleaned raw workbook in {time.time() - t0:.1f}s -> {config.SALES_CACHE}")
    return sales, report


def run(force: bool = False) -> dict:
    """Run the complete analysis and write all tables, charts and metrics."""
    t0 = time.time()
    sales, report = load_sales(force=force)
    if report:
        print(
            f"Raw rows: {report['raw_rows']:,} | clean rows: {report['clean_rows']:,} "
            f"({report['rows_removed_pct']}% removed)"
        )
    print(f"Clean dataset: {len(sales):,} line items, {sales['InvoiceNo'].nunique():,} orders")

    # --- analyses ---------------------------------------------------------
    monthly = analysis.monthly_revenue(sales)
    weekday = analysis.revenue_by_weekday(sales)
    heatmap = analysis.weekday_hour_matrix(sales)
    products_rev = analysis.top_products(sales, by="Revenue", n=10)
    products_units = analysis.top_products(sales, by="Units", n=10)
    countries_full = analysis.revenue_by_country(sales)
    countries = countries_full.head(10)

    rfm = data_cleaning.build_rfm(sales)
    rfm.to_csv(config.RFM_CACHE, index=False)
    segments = analysis.segment_summary(rfm)
    pareto = analysis.pareto_customers(rfm)
    frequency = analysis.purchase_frequency(rfm)
    basket = analysis.basket_size(sales)

    tables = {
        "monthly_revenue": monthly,
        "revenue_by_weekday": weekday,
        "weekday_hour_revenue": heatmap.reset_index(),
        "top_products_revenue": products_rev,
        "top_products_units": products_units,
        "revenue_by_country": countries,
        "rfm_segments": segments,
        "pareto_customers": pareto,
        "purchase_frequency": frequency.rename("customers").reset_index(),
    }
    for name, frame in tables.items():
        frame.to_csv(config.TABLES_DIR / f"{name}.csv", index=False)

    # --- charts -----------------------------------------------------------
    figures = {
        "01_monthly_revenue": visualization.plot_monthly_revenue,
        "02_top_products_revenue": visualization.plot_top_products,
        "03_revenue_by_country": visualization.plot_revenue_by_country,
        "04_rfm_segments": visualization.plot_segment_summary,
        "05_recency_vs_monetary": visualization.plot_recency_monetary,
        "06_purchase_frequency": visualization.plot_purchase_frequency,
        "07_weekday_hour_heatmap": visualization.plot_weekday_hour_heatmap,
        "08_customer_pareto": visualization.plot_pareto,
        "09_quantity_vs_price": visualization.plot_quantity_price,
    }
    inputs = {
        "01_monthly_revenue": monthly,
        "02_top_products_revenue": products_rev,
        "03_revenue_by_country": countries_full,
        "04_rfm_segments": segments,
        "05_recency_vs_monetary": rfm,
        "06_purchase_frequency": frequency,
        "07_weekday_hour_heatmap": heatmap,
        "08_customer_pareto": pareto,
        "09_quantity_vs_price": sales,
    }
    import matplotlib.pyplot as plt

    for name, plotter in figures.items():
        fig = plotter(inputs[name], save_path=config.FIGURES_DIR / f"{name}.png")
        plt.close(fig)

    metrics = analysis.key_metrics(sales, rfm, segments)
    metrics["basket_size"] = {
        "mean_units": round(float(basket.mean()), 2),
        "median_units": float(basket.median()),
        "p90_units": float(basket.quantile(0.9)),
    }
    metrics["segment_table"] = segments.to_dict(orient="records")
    config.METRICS_JSON.write_text(json.dumps(metrics, indent=2))

    # --- console summary --------------------------------------------------
    print("\n--- Key metrics ---")
    print(f"Date range            : {metrics['date_min'][:10]} -> {metrics['date_max'][:10]}")
    print(f"Total revenue         : £{metrics['revenue_total']:,.2f}")
    print(f"Orders                : {metrics['orders_total']:,}")
    print(f"Identified customers  : {metrics['customers_identified']:,}")
    print(f"Average order value   : £{metrics['avg_order_value']:,.2f}")
    print(f"Top 20% customers     : {metrics['top20_customer_revenue_share_pct']:.1f}% of revenue")
    print(f"Best month            : {metrics['best_month']['month']} (£{metrics['best_month']['revenue']:,.0f})")
    print(f"Top country           : {metrics['best_country']['country']} ({metrics['best_country']['share_pct']:.1f}%)")
    print(f"Top product           : {metrics['best_product']['description']} (£{metrics['best_product']['revenue']:,.0f})")
    print(f"Largest segment       : {metrics['largest_segment_by_revenue']['segment']} ({metrics['largest_segment_by_revenue']['revenue_share_pct']:.1f}% of revenue)")
    print(f"\nTables  -> {config.TABLES_DIR}")
    print(f"Figures -> {config.FIGURES_DIR}")
    print(f"Metrics -> {config.METRICS_JSON}")
    print(f"\nDone in {time.time() - t0:.1f}s")
    return metrics
