import os
from getpass import getpass

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from matplotlib.ticker import FuncFormatter
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ============================================================
# 1. DATABASE CONNECTION
# ============================================================

print("Connecting to PostgreSQL...")

password = getpass("Enter your PostgreSQL password: ")

connection_url = URL.create(
    drivername="postgresql+psycopg",
    username="postgres",
    password=password,
    host="localhost",
    port=5432,
    database="olist_analytics"
)

engine = create_engine(connection_url)


# ============================================================
# 2. OUTPUT DIRECTORIES
# ============================================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

IMAGE_DIR = os.path.join(PROJECT_ROOT, "images")
REPORT_DIR = os.path.join(PROJECT_ROOT, "reports")

os.makedirs(IMAGE_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)


# ============================================================
# 3. CHART FORMATTING HELPERS
# ============================================================

def format_millions(value, position):
    return f"R${value / 1_000_000:.1f}M"


def clean_category_name(name):

    category_labels = {
        "health_beauty": "Health & Beauty",
        "watches_gifts": "Watches & Gifts",
        "bed_bath_table": "Bed, Bath & Table",
        "sports_leisure": "Sports & Leisure",
        "computers_accessories": "Computers & Accessories",
        "furniture_decor": "Furniture & Decor",
        "housewares": "Housewares",
        "cool_stuff": "Cool Stuff",
        "auto": "Auto",
        "toys": "Toys",
    }

    return category_labels.get(
        name,
        name.replace("_", " ").title()
    )


# ============================================================
# 4. SQL QUERIES
# ============================================================

queries = {

    "monthly_revenue": """
        SELECT
            DATE_TRUNC('month', purchase_timestamp)::date AS month,
            COUNT(*) AS delivered_orders,
            ROUND(SUM(merchandise_revenue)::numeric, 2)
                AS merchandise_revenue
        FROM analytics.order_summary
        WHERE order_status = 'delivered'
        GROUP BY 1
        ORDER BY 1;
    """,

    "category_revenue": """
        SELECT
            COALESCE(product_category_name_english, 'Unknown')
                AS product_category,
            ROUND(SUM(item_price)::numeric, 2)
                AS merchandise_revenue
        FROM analytics.order_item_detail
        WHERE order_status = 'delivered'
        GROUP BY 1
        ORDER BY merchandise_revenue DESC
        LIMIT 10;
    """,

    "customer_segments": """
        SELECT
            customer_segment,
            COUNT(*) AS customer_count,
            ROUND(SUM(monetary)::numeric, 2)
                AS total_revenue
        FROM analytics.customer_segments
        GROUP BY customer_segment
        ORDER BY total_revenue DESC;
    """,

    "delivery_performance": """
        SELECT
            CASE
                WHEN delivered_late = TRUE THEN 'Late'
                WHEN delivered_late = FALSE THEN 'On Time'
                ELSE 'Unknown'
            END AS delivery_status,
            COUNT(*) AS delivered_orders,
            ROUND(AVG(average_review_score)::numeric, 2)
                AS average_review_score
        FROM analytics.order_summary
        WHERE order_status = 'delivered'
        GROUP BY 1
        ORDER BY delivered_orders DESC;
    """,

    "state_delivery": """
        SELECT
            c.customer_state,
            COUNT(*) AS delivered_orders,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE o.delivered_late = TRUE
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS late_delivery_percentage
        FROM analytics.order_summary o
        JOIN analytics.customers c
            ON o.customer_id = c.customer_id
        WHERE o.order_status = 'delivered'
          AND o.delivered_late IS NOT NULL
        GROUP BY c.customer_state
        HAVING COUNT(*) >= 100
        ORDER BY late_delivery_percentage DESC;
    """,

    "national_delivery_rate": """
        SELECT
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE delivered_late = TRUE
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS national_late_delivery_percentage
        FROM analytics.order_summary
        WHERE order_status = 'delivered'
          AND delivered_late IS NOT NULL;
    """,

    "cohort_retention": """
        SELECT
            cohort_month,
            activity_month,
            month_number,
            cohort_size,
            active_customers,
            retention_percentage
        FROM analytics.customer_cohort_retention
        ORDER BY cohort_month, month_number;
    """
}


# ============================================================
# 5. RETRIEVE DATA AND EXPORT CSV FILES
# ============================================================

print("\nRetrieving analytical data...")

data = {}

try:

    with engine.connect() as connection:

        for name, query in queries.items():

            data[name] = pd.read_sql_query(
                text(query),
                connection
            )

            data[name].to_csv(
                os.path.join(REPORT_DIR, f"{name}.csv"),
                index=False
            )

            print(
                f"Retrieved {name}: "
                f"{len(data[name])} rows"
            )


    # ========================================================
    # 6. CHART 1: MONTHLY REVENUE
    # ========================================================

    print("\nGenerating Chart 1: Monthly Revenue...")

    df = data["monthly_revenue"].copy()

    df["month"] = pd.to_datetime(df["month"])

    fig, ax = plt.subplots(figsize=(12, 6))

    # Highlight early marketplace activity
    ax.axvspan(
        pd.Timestamp("2016-09-01"),
        pd.Timestamp("2017-01-01"),
        alpha=0.12,
        label="Early marketplace activity"
    )

    ax.plot(
        df["month"],
        df["merchandise_revenue"],
        marker="o",
        linewidth=2
    )

    ax.set_title(
        "Monthly Merchandise Revenue",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Purchase Month")
    ax.set_ylabel("Merchandise Revenue (BRL)")

    ax.yaxis.set_major_formatter(
        FuncFormatter(format_millions)
    )

    ax.xaxis.set_major_locator(
        mdates.MonthLocator(interval=2)
    )

    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%b %Y")
    )

    ax.text(
        pd.Timestamp("2016-11-01"),
        0.85,
        "Sparse early activity",
        transform=ax.get_xaxis_transform(),
        fontsize=9,
        ha="center"
    )

    ax.legend()
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()

    fig.savefig(
        os.path.join(IMAGE_DIR, "monthly_revenue.png"),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ========================================================
    # 7. CHART 2: TOP PRODUCT CATEGORIES
    # ========================================================

    print("Generating Chart 2: Product Categories...")

    df = data["category_revenue"].copy()

    df["category_label"] = df["product_category"].apply(
        clean_category_name
    )

    df = df.sort_values("merchandise_revenue")

    fig, ax = plt.subplots(figsize=(11, 7))

    bars = ax.barh(
        df["category_label"],
        df["merchandise_revenue"]
    )

    ax.set_title(
        "Top 10 Product Categories by Revenue",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Merchandise Revenue (BRL)")
    ax.set_ylabel("Product Category")

    ax.xaxis.set_major_formatter(
        FuncFormatter(format_millions)
    )

    labels = [
        f"R${value / 1_000_000:.2f}M"
        for value in df["merchandise_revenue"]
    ]

    ax.bar_label(
        bars,
        labels=labels,
        padding=4,
        fontsize=9
    )

    ax.grid(axis="x", alpha=0.3)
    ax.set_axisbelow(True)

    fig.tight_layout()

    fig.savefig(
        os.path.join(IMAGE_DIR, "category_revenue.png"),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ========================================================
    # 8. CHART 3: CUSTOMER SEGMENT REVENUE
    # ========================================================

    print("Generating Chart 3: Customer Segments...")

    df = data["customer_segments"].sort_values(
        "total_revenue"
    )

    fig, ax = plt.subplots(figsize=(11, 7))

    bars = ax.barh(
        df["customer_segment"],
        df["total_revenue"]
    )

    fig.suptitle(
        "Historical Realized Revenue by RFM Segment",
        fontsize=15,
        fontweight="bold",
        y=0.98
    )

    ax.set_title(
        "September 2016 – August 2018 | Cumulative historical spend",
        fontsize=10,
        pad=18
    )

    ax.set_xlabel("Historical Merchandise Revenue (BRL)")
    ax.set_ylabel("Customer Segment")

    ax.xaxis.set_major_formatter(
        FuncFormatter(format_millions)
    )

    labels = [
        f"R${value / 1_000_000:.2f}M"
        for value in df["total_revenue"]
    ]

    ax.bar_label(
        bars,
        labels=labels,
        padding=4,
        fontsize=9
    )

    fig.text(
        0.12,
        0.015,
        "Historical realized customer spending, not predicted customer lifetime value.",
        fontsize=9
    )

    ax.grid(axis="x", alpha=0.3)
    ax.set_axisbelow(True)

    fig.tight_layout(rect=[0, 0.05, 1, 0.92])

    fig.savefig(
        os.path.join(
            IMAGE_DIR,
            "customer_segment_revenue.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ========================================================
    # 9. CHART 4: DELIVERY PERFORMANCE AND REVIEWS
    # ========================================================

    print("Generating Chart 4: Delivery Performance...")

    df = data["delivery_performance"].copy()

    # Exclude orders with unknown delivery status
    df = df[
        df["delivery_status"].isin(["On Time", "Late"])
    ].copy()

    fig, ax = plt.subplots(figsize=(9, 6))

    bars = ax.bar(
        df["delivery_status"],
        df["average_review_score"]
    )

    ax.set_title(
        "Average Customer Review by Delivery Status",
        fontsize=15,
        fontweight="bold"
    )

    ax.set_xlabel("Delivery Status")
    ax.set_ylabel("Average Review Score (1–5)")

    ax.set_ylim(0, 5)

    # Display sample sizes
    for bar, (_, row) in zip(bars, df.iterrows()):

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.08,
            f"n={row['delivered_orders']:,}",
            ha="center",
            fontsize=10
        )

    ax.text(
        0.5,
        -0.13,
        "Eight orders with unknown delivery status excluded.",
        transform=ax.transAxes,
        ha="center",
        fontsize=9
    )

    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)

    fig.tight_layout()

    fig.savefig(
        os.path.join(
            IMAGE_DIR,
            "delivery_review_comparison.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ========================================================
    # 10. CHART 5: LATE DELIVERY BY CUSTOMER STATE
    # ========================================================

    print("Generating Chart 5: Late Delivery by State...")

    df = data["state_delivery"].sort_values(
        "late_delivery_percentage"
    )

    national_rate = data["national_delivery_rate"].iloc[0][
        "national_late_delivery_percentage"
    ]

    fig, ax = plt.subplots(figsize=(11, 8))

    bars = ax.barh(
        df["customer_state"],
        df["late_delivery_percentage"]
    )

    fig.suptitle(
        "Late Delivery Rate by Customer State",
        fontsize=16,
        fontweight="bold",
        y=0.98
    )

    ax.set_title(
        "States with at least 100 delivered orders",
        fontsize=10,
        pad=18
    )

    ax.set_xlabel("Late Deliveries (%)")
    ax.set_ylabel("Customer State")

    # National average reference line
    ax.axvline(
        national_rate,
        linestyle="--",
        linewidth=1.5,
        label=f"National average: {national_rate:.2f}%"
    )

    # Percentage labels
    ax.bar_label(
        bars,
        labels=[
            f"{value:.1f}%"
            for value in df["late_delivery_percentage"]
        ],
        padding=4,
        fontsize=8
    )

    ax.set_xlim(
        0,
        df["late_delivery_percentage"].max() * 1.2
    )

    ax.legend()
    ax.grid(axis="x", alpha=0.3)
    ax.set_axisbelow(True)

    fig.tight_layout(rect=[0, 0, 1, 0.92])

    fig.savefig(
        os.path.join(
            IMAGE_DIR,
            "late_delivery_by_state.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ========================================================
    # 11. CHART 6: CUSTOMER COHORT RETENTION HEATMAP
    # ========================================================

    print("Generating Chart 6: Cohort Retention Heatmap...")

    df = data["cohort_retention"].copy()

    if df.empty:
        raise ValueError(
            "The cohort retention query returned no rows. "
            "Check analytics.customer_cohort_retention."
        )

    df["cohort_month"] = pd.to_datetime(df["cohort_month"])
    df["month_number"] = df["month_number"].astype(int)
    df["retention_percentage"] = pd.to_numeric(
        df["retention_percentage"],
        errors="coerce"
    )

    # Keep the full cohort list, including the latest cohort,
    # which has no observable post-acquisition month yet.
    cohort_sizes = (
        df.groupby("cohort_month")["cohort_size"]
        .first()
        .sort_index()
    )

    # Month 0 is 100% by construction because it represents
    # each cohort's initial purchase month. Exclude it from
    # the heatmap so the color scale highlights repeat activity.
    df = df[df["month_number"] >= 1].copy()

    retention_matrix = df.pivot(
        index="cohort_month",
        columns="month_number",
        values="retention_percentage"
    ).sort_index()

    if retention_matrix.empty:
        raise ValueError(
            "No post-acquisition cohort periods are available "
            "to display in the retention heatmap."
        )

    # Preserve missing future periods as NaN rather than
    # incorrectly displaying them as zero-percent retention.
    retention_matrix = retention_matrix.reindex(
        index=cohort_sizes.index,
        columns=range(
            1,
            int(retention_matrix.columns.max()) + 1
        )
    )

    values = retention_matrix.to_numpy(dtype=float)
    masked_values = np.ma.masked_invalid(values)

    # The observed post-acquisition retention values are
    # concentrated below 1%. A 0–1% color scale makes these
    # differences visible; labels retain their actual values.
    color_scale_max = 1.0

    figure_height = max(7, len(retention_matrix.index) * 0.38)

    fig, ax = plt.subplots(
        figsize=(13, figure_height)
    )

    cmap = plt.get_cmap("YlGnBu").copy()
    cmap.set_bad(color="#eeeeee")

    heatmap = ax.imshow(
        masked_values,
        aspect="auto",
        interpolation="nearest",
        cmap=cmap,
        vmin=0,
        vmax=color_scale_max
    )

    # Include cohort sizes in row labels so very small cohorts
    # can be interpreted with appropriate caution.
    ax.set_yticks(range(len(retention_matrix.index)))
    ax.set_yticklabels([
        f"{month:%b %Y} (n={int(cohort_sizes.loc[month]):,})"
        for month in retention_matrix.index
    ])

    month_numbers = retention_matrix.columns.to_list()

    ax.set_xticks(range(len(month_numbers)))
    ax.set_xticklabels(
        [f"Month {month}" for month in month_numbers],
        rotation=45,
        ha="right"
    )

    ax.set_xlabel("Months Since First Purchase")
    ax.set_ylabel("Customer Acquisition Cohort")

    fig.suptitle(
        "Customer Cohort Retention",
        fontsize=16,
        fontweight="bold",
        y=0.99
    )

    ax.set_title(
        "Share of each cohort making another purchase in subsequent months",
        fontsize=10,
        pad=14
    )

    # Annotate observed values. Missing future periods are left blank.
    for row_index in range(values.shape[0]):
        for column_index in range(values.shape[1]):

            value = values[row_index, column_index]

            if np.isfinite(value):
                text_color = (
                    "white" if value >= color_scale_max * 0.55
                    else "black"
                )

                ax.text(
                    column_index,
                    row_index,
                    f"{value:.2f}%",
                    ha="center",
                    va="center",
                    fontsize=7,
                    color=text_color
                )

    colorbar = fig.colorbar(
        heatmap,
        ax=ax,
        pad=0.02
    )

    colorbar.set_label("Customer Retention (%)")
    colorbar.set_ticks(np.linspace(0, color_scale_max, 6))

    ax.set_xticks(
        np.arange(-0.5, len(month_numbers), 1),
        minor=True
    )

    ax.set_yticks(
        np.arange(-0.5, len(retention_matrix.index), 1),
        minor=True
    )

    ax.grid(
        which="minor",
        color="white",
        linestyle="-",
        linewidth=1
    )

    ax.tick_params(
        which="minor",
        bottom=False,
        left=False
    )

    fig.text(
        0.12,
        0.015,
        "Month 0 excluded because all cohort members make their initial purchase then. "
        "Small cohorts should be interpreted cautiously. Color scale: 0–1%; "
        "labels show actual retention.",
        fontsize=8
    )

    fig.tight_layout(rect=[0, 0.05, 1, 0.96])

    fig.savefig(
        os.path.join(
            IMAGE_DIR,
            "cohort_retention_heatmap.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ========================================================
    # 12. COMPLETION
    # ========================================================

    print("\nVisualization generation completed.")

    print(f"Charts saved to: {IMAGE_DIR}")
    print(f"Data exports saved to: {REPORT_DIR}")

    print("\nGenerated charts:")

    for filename in [
        "monthly_revenue.png",
        "category_revenue.png",
        "customer_segment_revenue.png",
        "delivery_review_comparison.png",
        "late_delivery_by_state.png",
        "cohort_retention_heatmap.png"
    ]:

        print(f" - {filename}")


finally:

    engine.dispose()
