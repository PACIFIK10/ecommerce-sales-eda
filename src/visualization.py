"""Matplotlib / Seaborn charts for the e-commerce EDA.

Every function builds a figure and returns it. Pass ``save_path`` to also
write a PNG; the notebook calls the same functions without saving.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid", context="notebook", palette="deep")
plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "axes.edgecolor": "#cccccc",
    }
)

BLUE = "#4C72B0"
RED = "#C44E52"
GREEN = "#55A868"
ORANGE = "#DD8452"
PURPLE = "#8172B3"


def _finish(fig: plt.Figure, save_path: Path | None = None) -> plt.Figure:
    fig.tight_layout()
    if save_path is not None:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=160, bbox_inches="tight")
    return fig


def _money(x, _pos=None) -> str:
    return f"£{x / 1000:.0f}k"


def _pct(x, _pos=None) -> str:
    return f"{x:.0f}%"


# --------------------------------------------------------------------------- #
# Trends
# --------------------------------------------------------------------------- #
def plot_monthly_revenue(
    monthly: pd.DataFrame, save_path: Path | None = None
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(11, 5.5))
    sns.barplot(data=monthly, x="Month", y="Revenue", color=BLUE, ax=ax)
    ax.set_title("Monthly revenue and order volume")
    ax.set_xlabel("")
    ax.set_ylabel("Revenue")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(_money))
    ax.tick_params(axis="x", rotation=45)

    ax2 = ax.twinx()
    ax2.plot(
        monthly["Month"],
        monthly["Orders"],
        color=RED,
        marker="o",
        linewidth=2,
        label="Orders",
    )
    ax2.set_ylabel("Orders", color=RED)
    ax2.tick_params(axis="y", colors=RED)
    ax2.grid(False)

    handles = [
        plt.Rectangle((0, 0), 1, 1, color=BLUE, label="Revenue"),
        plt.Line2D([0], [0], color=RED, marker="o", label="Orders"),
    ]
    ax.legend(handles=handles, loc="upper left", frameon=True)
    fig.text(
        0.99,
        -0.02,
        "Note: December 2011 is partial — the dataset ends on 9 Dec 2011.",
        ha="right",
        fontsize=8,
        color="#777777",
    )
    return _finish(fig, save_path)


def plot_weekday_hour_heatmap(
    matrix: pd.DataFrame, save_path: Path | None = None
) -> plt.Figure:
    # Drop hours with no sales at all (shop is closed late night).
    matrix = matrix.loc[:, (matrix.sum(axis=0) > 0)]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    sns.heatmap(
        matrix / 1000,
        cmap="YlOrRd",
        ax=ax,
        linewidths=0.4,
        linecolor="white",
        cbar_kws={"label": "Revenue (£k)"},
    )
    ax.set_title("When do sales happen? Revenue by weekday and hour")
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("")
    return _finish(fig, save_path)


# --------------------------------------------------------------------------- #
# Products and geography
# --------------------------------------------------------------------------- #
def plot_top_products(
    products: pd.DataFrame, save_path: Path | None = None
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10.5, 6))
    sns.barplot(
        data=products.sort_values("Revenue"),
        y="Description",
        x="Revenue",
        color=BLUE,
        ax=ax,
    )
    for i, row in enumerate(products.sort_values("Revenue").itertuples()):
        ax.text(
            row.Revenue,
            i,
            f"  £{row.Revenue:,.0f}",
            va="center",
            fontsize=9,
            color="#333333",
        )
    ax.set_title("Top 10 products by revenue")
    ax.set_xlabel("Revenue")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(_money))
    ax.set_xlim(0, products["Revenue"].max() * 1.22)
    return _finish(fig, save_path)


def plot_revenue_by_country(
    countries: pd.DataFrame, save_path: Path | None = None
) -> plt.Figure:
    """UK vs international split, plus the leading international markets."""
    uk_rows = countries[countries["Country"] == "United Kingdom"]
    uk_share = float(uk_rows["RevenueSharePct"].iloc[0]) if len(uk_rows) else 0.0
    international = countries[countries["Country"] != "United Kingdom"].head(9)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13, 5.4), gridspec_kw={"width_ratios": [1, 2.1]}
    )

    ax1.pie(
        [uk_share, 100 - uk_share],
        labels=["United Kingdom", "International"],
        autopct="%1.1f%%",
        colors=[GREEN, "#B7CDB9"],
        startangle=90,
        wedgeprops=dict(width=0.42, edgecolor="white"),
        textprops={"fontsize": 10},
    )
    ax1.set_title("Revenue split: UK vs international")

    sns.barplot(
        data=international.sort_values("Revenue"),
        y="Country",
        x="Revenue",
        color=GREEN,
        ax=ax2,
    )
    for i, row in enumerate(international.sort_values("Revenue").itertuples()):
        ax2.text(
            row.Revenue,
            i,
            f"  £{row.Revenue:,.0f} ({row.RevenueSharePct:.1f}%)",
            va="center",
            fontsize=9,
            color="#333333",
        )
    ax2.set_title("Top international markets")
    ax2.set_xlabel("Revenue")
    ax2.set_ylabel("")
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(_money))
    ax2.set_xlim(0, international["Revenue"].max() * 1.45)
    return _finish(fig, save_path)


# --------------------------------------------------------------------------- #
# Customers
# --------------------------------------------------------------------------- #
def plot_segment_summary(
    segments: pd.DataFrame, save_path: Path | None = None
) -> plt.Figure:
    from . import config

    order = [s for s in config.SEGMENT_ORDER if s in set(segments["Segment"])]
    data = segments.set_index("Segment").loc[order].reset_index()

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.4), sharey=True)
    for ax, value, title, color, fmt in (
        (axes[0], "CustomerSharePct", "Share of customers", PURPLE, _pct),
        (axes[1], "RevenueSharePct", "Share of revenue", ORANGE, _pct),
    ):
        sns.barplot(y="Segment", x=value, data=data, color=color, ax=ax)
        ax.set_title(title)
        ax.set_xlabel("%")
        ax.set_ylabel("")
        ax.set_xlim(0, max(10, data[value].max() * 1.2))
        ax.xaxis.set_major_formatter(mtick.FuncFormatter(_pct))
        for i, v in enumerate(data[value]):
            ax.text(v, i, f" {v:.1f}%", va="center", fontsize=9, color="#333333")

    fig.suptitle("RFM customer segments", fontsize=14, fontweight="bold", y=1.02)
    return _finish(fig, save_path)


def plot_recency_monetary(
    rfm: pd.DataFrame, save_path: Path | None = None
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10.5, 6))
    sns.scatterplot(
        data=rfm,
        x="Recency",
        y="Monetary",
        hue="Segment",
        s=22,
        alpha=0.65,
        linewidth=0,
        ax=ax,
    )
    ax.set_yscale("log")
    ax.set_title("Customer value: recency vs total spend")
    ax.set_xlabel("Recency (days since last order)")
    ax.set_ylabel("Total spend (log scale)")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"£{x:,.0f}"))
    ax.legend(title="Segment", bbox_to_anchor=(1.02, 1), loc="upper left", frameon=True)
    return _finish(fig, save_path)


def plot_purchase_frequency(
    frequency: pd.Series, save_path: Path | None = None
) -> plt.Figure:
    counts = frequency.sort_index()
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.scatter(counts.index, counts.values, s=22, alpha=0.75, color=BLUE, linewidth=0)
    ax.plot(counts.index, counts.values, color=BLUE, alpha=0.3, linewidth=1)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("How often do customers buy? (log-log scale)")
    ax.set_xlabel("Orders per customer")
    ax.set_ylabel("Number of customers")
    ax.grid(True, which="both", alpha=0.3)
    return _finish(fig, save_path)


def plot_pareto(
    pareto: pd.DataFrame, save_path: Path | None = None
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    ax.plot(
        pareto["CustomerSharePct"],
        pareto["RevenueSharePct"],
        color=BLUE,
        linewidth=2.5,
        label="Cumulative revenue",
    )
    ax.fill_between(
        pareto["CustomerSharePct"], pareto["RevenueSharePct"], alpha=0.12, color=BLUE
    )
    ax.plot([0, 100], [0, 100], linestyle="--", color="#999999", label="Perfect equality")
    ax.axhline(80, color=RED, linestyle=":", linewidth=1.5)
    ax.axvline(20, color=RED, linestyle=":", linewidth=1.5)

    at20 = float(
        pareto.loc[pareto["CustomerSharePct"] <= 20, "RevenueSharePct"].max()
    )
    ax.annotate(
        f"Top 20% of customers\n= {at20:.0f}% of revenue",
        xy=(20, at20),
        xytext=(38, at20 - 15),
        arrowprops=dict(arrowstyle="->", color=RED, lw=1.5),
        fontsize=10,
        color=RED,
    )
    ax.set_title("Revenue concentration across customers")
    ax.set_xlabel("Cumulative % of customers (highest spend first)")
    ax.set_ylabel("Cumulative % of revenue")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 102)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(_pct))
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(_pct))
    ax.legend(loc="lower right")
    return _finish(fig, save_path)


def plot_quantity_price(
    sales: pd.DataFrame, save_path: Path | None = None, sample: int = 20_000
) -> plt.Figure:
    data = sales.sample(min(sample, len(sales)), random_state=42)
    fig, ax = plt.subplots(figsize=(10, 6))
    sc = ax.scatter(
        data["UnitPrice"],
        data["Quantity"],
        c=data["Revenue"],
        cmap="viridis",
        norm=mcolors.LogNorm(
            vmin=max(1, data["Revenue"].min()),
            vmax=max(1, data["Revenue"].max()),
        ),
        s=10,
        alpha=0.5,
        linewidth=0,
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("Line items: quantity vs unit price (colour = revenue)")
    ax.set_xlabel("Unit price (£, log scale)")
    ax.set_ylabel("Quantity (log scale)")
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("Revenue per line (£, log scale)")
    cbar.formatter = mtick.FuncFormatter(lambda x, _: f"£{x:,.0f}")
    cbar.update_ticks()
    return _finish(fig, save_path)
