# E-commerce Sales - Exploratory Data Analysis

End-to-end EDA of **541,909 real transactions** from a UK-based online gift retailer (Dec 2010 – Dec 2011), built with **Python, Pandas, NumPy, Matplotlib and Seaborn**.

The project covers the full workflow: data cleaning, feature engineering, exploratory analysis, RFM customer segmentation, and publication-ready visualisations.

![Monthly revenue and order volume](reports/figures/01_monthly_revenue.png)

## Key findings

| Metric | Result |
|---|---|
| Clean dataset | 524,878 line items · 19,960 orders · 4,338 customers · 4,015 products |
| Total revenue | **£10.64M** |
| Average order value | **£533.17** (median basket: 150 units) |
| Peak month | **Nov 2011 — £1.50M** (80% above an average complete month) |
| Geography | **UK = 84.6%** of revenue; Netherlands, Ireland, Germany, France lead internationally |
| Top product | **Regency Cake Stand 3 Tier — £174k** |
| Customer concentration | **Top 20% of customers = 74.7% of revenue** |
| Best segment | **Champions: 21.7% of customers → 64.5% of revenue** |
| Revenue at risk | 382 "cooling" big spenders = **10.2% of revenue** |
| Trading pattern | **No Saturday sales**; peak Tue/Thu 09:00–15:00 |

### Customer segments (RFM)

![RFM customer segments](reports/figures/04_rfm_segments.png)

### When sales happen

![Revenue by weekday and hour](reports/figures/07_weekday_hour_heatmap.png)

## Dataset

[UCI Machine Learning Repository — Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)

| Column | Description |
|---|---|
| `InvoiceNo` | Invoice number; `C` prefix = cancellation |
| `StockCode` | Product code |
| `Description` | Product name |
| `Quantity` | Units per line item |
| `InvoiceDate` | Transaction timestamp |
| `UnitPrice` | Price per unit (£) |
| `CustomerID` | Customer identifier (missing for guest checkouts) |
| `Country` | Customer country |

> Raw data is not committed (23 MB). `scripts/download_data.py` fetches it automatically.

## Project structure

```
.
├── data/
│   ├── raw/                     # downloaded UCI workbook (git-ignored)
│   └── processed/               # cleaned sales + RFM caches (git-ignored)
├── notebooks/
│   └── ecommerce_eda.ipynb      # executed narrative analysis
├── reports/
│   ├── ecommerce_eda.html       # static HTML render of the notebook
│   ├── figures/                 # 9 publication-ready charts
│   ├── tables/                  # CSV aggregates
│   ├── data_cleaning_report.json
│   └── key_metrics.json
├── scripts/
│   └── download_data.py         # fetch the raw dataset
├── src/
│   ├── config.py                # paths and constants
│   ├── data_cleaning.py         # cleaning + RFM feature engineering
│   ├── analysis.py              # aggregations and metrics
│   ├── visualization.py         # matplotlib / seaborn charts
│   └── pipeline.py              # orchestrates the full run
├── run_analysis.py              # CLI entry point
├── requirements.txt
└── README.md
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1. Download the raw dataset (~23 MB)
python scripts/download_data.py

# 2. Run the full pipeline (cleaning → analysis → charts → metrics)
python run_analysis.py

# 3. Open the narrative notebook
jupyter notebook notebooks/ecommerce_eda.ipynb
```

`run_analysis.py` caches the cleaned data, so later runs finish in ~5 seconds. Use `python run_analysis.py --force` to re-clean the raw workbook.

## Methodology

### 1. Data cleaning

Starting from 541,909 raw rows:

- remove cancelled invoices (`InvoiceNo` starting with `C`) — 9,288 rows
- drop non-positive quantities / prices — 2,517 rows
- remove exact duplicate line items — 5,226 rows
- normalise stock codes and descriptions; parse dates; add `Revenue`, `Month`, `Weekday`, `Hour`

Result: **524,878 clean line items (3.14% removed)**. Guest checkouts (25.2% of rows, no `CustomerID`) are kept for sales analysis but excluded from customer-level RFM.

### 2. Analysis

- **Trends:** monthly revenue, orders, active customers, average order value
- **Products:** rankings by revenue and units (postage/manual/adjustment codes excluded)
- **Geography:** revenue and order share by country
- **Behaviour:** revenue by weekday × hour, basket size, purchase frequency, quantity vs price
- **Customers:** RFM quintile scores (1–5) with rule-based segments: Champions, Loyal, New/Promising, Big Spenders–Cooling, Needs Attention, At Risk, Lost/Hibernating
- **Concentration:** Pareto curve of cumulative customer revenue

### 3. Visualisations

| Chart | File |
|---|---|
| Monthly revenue & orders | `reports/figures/01_monthly_revenue.png` |
| Top products by revenue | `reports/figures/02_top_products_revenue.png` |
| UK vs international revenue | `reports/figures/03_revenue_by_country.png` |
| RFM segments | `reports/figures/04_rfm_segments.png` |
| Recency vs spend | `reports/figures/05_recency_vs_monetary.png` |
| Purchase frequency | `reports/figures/06_purchase_frequency.png` |
| Weekday × hour heatmap | `reports/figures/07_weekday_hour_heatmap.png` |
| Customer Pareto curve | `reports/figures/08_customer_pareto.png` |
| Quantity vs unit price | `reports/figures/09_quantity_vs_price.png` |

## Business recommendations

1. **Protect Q4.** Sep–Nov generate ~35% of annual revenue. Lock in stock, packaging and staffing from September and launch gifting campaigns in early October.
2. **Reward Champions.** 942 customers drive 64.5% of revenue. Give them early access and dedicated support; retention here matters more than mass acquisition.
3. **Win back cooling big spenders.** 382 high-value customers (avg £2,376) have not ordered for ~133 days and represent 10.2% of revenue.
4. **Treat international hubs as B2B.** The Netherlands and Ireland are high-revenue, low-customer-count markets — wholesale accounts, not mass retail.
5. **Staff to real trading hours.** No Saturday trade; Tue/Thu mornings are the peak. Align support and warehouse shifts accordingly.
6. **Convert guests.** 16.5% of revenue comes from unidentified guest checkouts; account creation grows the addressable base for CRM.

## Skills demonstrated

`data cleaning` · `feature engineering` · `pandas groupby/aggregation` · `pivot tables` · `exploratory data analysis` · `RFM segmentation` · `Pareto analysis` · `matplotlib/seaborn visualisation` · `modular Python project design` · `reproducible analysis pipeline`

## Limitations & next steps

- **One year of data** — seasonality is based on a single Christmas cycle.
- **Gross revenue** — cancellations/returns are removed rather than netted, so figures exclude refunds entirely.
- **Partial final month** — data ends 9 Dec 2011; December is not a full month.
- **RFM thresholds** are quintiles; segment cut-offs should be tuned with domain input.
- Next: cohort retention analysis, market-basket / association rules, demand forecasting, and a Power BI / Streamlit dashboard on top of the aggregates.
