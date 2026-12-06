
import streamlit as st
import pandas as pd
import plotly.express as px

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Olist E-Commerce Analytics",
    page_icon="📊",
    layout="wide"
)

st.title("Olist E-Commerce Analytics")
st.caption(
    "Business Intelligence and Customer Analytics "
    "| Brazilian E-Commerce Public Dataset"
)



# ============================================================
# 2. DATABASE CONNECTION
# ============================================================

@st.cache_resource
def get_engine():

    db_config = st.secrets["database"]

    host = db_config["host"]

    # Require SSL for remote Neon connections.
    # Keep local PostgreSQL connections unchanged.
    connection_options = {}

    if ".neon.tech" in host:
        connection_options = {
            "sslmode": "require",
            "channel_binding": "require"
        }

    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=db_config["username"],
        password=db_config["password"],
        host=host,
        port=int(db_config["port"]),
        database=db_config["database"],
        query=connection_options
    )

    return create_engine(
        connection_url,
        pool_pre_ping=True
    )


engine = get_engine()

# ============================================================
# 3. DATA RETRIEVAL HELPER
# ============================================================

@st.cache_data(ttl=600)
def load_data(query):

    with engine.connect() as connection:
        return pd.read_sql_query(
            text(query),
            connection
        )


# ============================================================
# 4. SIDEBAR NAVIGATION
# ============================================================

st.sidebar.title("Dashboard Navigation")

page = st.sidebar.radio(
    "Select an analysis section",
    [
        "Executive Overview",
        "Revenue Analysis",
        "Customer Analysis",
        "Delivery Analysis",
        "Payment Analysis"
    ]
)


# ============================================================
# 5. EXECUTIVE OVERVIEW
# ============================================================

if page == "Executive Overview":

    st.header("Executive Overview")

    kpi_query = """
        SELECT
            COUNT(*) AS delivered_orders,
            COUNT(DISTINCT customer_unique_id)
                AS unique_customers,
            SUM(item_count) AS items_sold,
            SUM(merchandise_revenue)
                AS merchandise_revenue,
            SUM(freight_revenue)
                AS freight_revenue,
            AVG(order_item_total) AS average_order_value
        FROM analytics.order_summary
        WHERE order_status = 'delivered';
    """

    kpi = load_data(kpi_query).iloc[0]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Delivered Orders",
        f"{kpi['delivered_orders']:,.0f}"
    )

    col2.metric(
        "Unique Customers",
        f"{kpi['unique_customers']:,.0f}"
    )

    col3.metric(
        "Items Sold",
        f"{kpi['items_sold']:,.0f}"
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "Merchandise Revenue",
        f"R${kpi['merchandise_revenue']:,.2f}"
    )

    col5.metric(
        "Freight Revenue",
        f"R${kpi['freight_revenue']:,.2f}"
    )

    col6.metric(
        "Average Order Value",
        f"R${kpi['average_order_value']:,.2f}"
    )

    st.divider()

    st.subheader("Monthly Revenue")

    monthly_query = """
        SELECT
            DATE_TRUNC('month', purchase_timestamp)::date
                AS month,
            SUM(merchandise_revenue)
                AS merchandise_revenue,
            SUM(freight_revenue)
                AS freight_revenue
        FROM analytics.order_summary
        WHERE order_status = 'delivered'
        GROUP BY 1
        ORDER BY 1;
    """

    monthly = load_data(monthly_query)

    monthly["month"] = pd.to_datetime(monthly["month"])

    fig = px.line(
        monthly,
        x="month",
        y="merchandise_revenue",
        markers=True,
        title="Monthly Merchandise Revenue",
        labels={
            "month": "Month",
            "merchandise_revenue": "Revenue (BRL)"
        }
    )

    fig.update_layout(
        hovermode="x unified"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Top Product Categories")

    category_query = """
        SELECT
            COALESCE(
                product_category_name_english,
                'Unknown'
            ) AS category,
            SUM(item_price) AS revenue
        FROM analytics.order_item_detail
        WHERE order_status = 'delivered'
        GROUP BY 1
        ORDER BY revenue DESC
        LIMIT 10;
    """

    categories = load_data(category_query)

    fig = px.bar(
        categories.sort_values("revenue"),
        x="revenue",
        y="category",
        orientation="h",
        title="Top 10 Categories by Merchandise Revenue",
        labels={
            "revenue": "Revenue (BRL)",
            "category": "Product Category"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ============================================================
# 6. PLACEHOLDER SECTIONS
# ============================================================


elif page == "Revenue Analysis":

    st.header("Revenue Analysis")
    st.caption(
        "Explore merchandise revenue, freight revenue, "
        "product categories, and geographic performance."
    )

    # --------------------------------------------------------
    # DATE FILTER
    # --------------------------------------------------------

    date_query = """
        SELECT
            MIN(DATE_TRUNC('month', purchase_timestamp)::date)
                AS min_month,
            MAX(DATE_TRUNC('month', purchase_timestamp)::date)
                AS max_month
        FROM analytics.order_summary
        WHERE order_status = 'delivered';
    """

    date_range = load_data(date_query).iloc[0]

    min_month = pd.to_datetime(date_range["min_month"])
    max_month = pd.to_datetime(date_range["max_month"])

    selected_dates = st.date_input(
        "Select reporting period",
        value=(min_month.date(), max_month.date()),
        min_value=min_month.date(),
        max_value=max_month.date()
    )

    if len(selected_dates) == 2:

        start_date, end_date = selected_dates

        start_date = pd.Timestamp(start_date)
        end_date = pd.Timestamp(end_date) + pd.offsets.MonthEnd(0)

        # ----------------------------------------------------
        # MONTHLY REVENUE
        # ----------------------------------------------------

        monthly_query = """
            SELECT
                DATE_TRUNC('month', purchase_timestamp)::date
                    AS month,
                SUM(merchandise_revenue)
                    AS merchandise_revenue,
                SUM(freight_revenue)
                    AS freight_revenue,
                SUM(order_item_total)
                    AS total_order_value,
                COUNT(*) AS delivered_orders
            FROM analytics.order_summary
            WHERE order_status = 'delivered'
              AND purchase_timestamp >= :start_date
              AND purchase_timestamp < :end_date
            GROUP BY 1
            ORDER BY 1;
        """

        with engine.connect() as connection:
            monthly = pd.read_sql_query(
                text(monthly_query),
                connection,
                params={
                    "start_date": start_date,
                    "end_date": end_date + pd.Timedelta(days=1)
                }
            )

        monthly["month"] = pd.to_datetime(monthly["month"])

        st.subheader("Monthly Revenue Trends")

        fig = px.line(
            monthly,
            x="month",
            y=["merchandise_revenue", "freight_revenue"],
            markers=True,
            title="Monthly Merchandise and Freight Revenue",
            labels={
                "month": "Purchase Month",
                "value": "Revenue (BRL)",
                "variable": "Revenue Type"
            }
        )

        fig.update_layout(
            hovermode="x unified",
            legend_title_text="Revenue Type"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        # ----------------------------------------------------
        # REVENUE KPIS
        # ----------------------------------------------------

        total_merchandise = monthly["merchandise_revenue"].sum()
        total_freight = monthly["freight_revenue"].sum()
        total_orders = monthly["delivered_orders"].sum()

        total_revenue = total_merchandise + total_freight

        average_order_value = (
            total_revenue / total_orders
            if total_orders > 0 else 0
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Merchandise Revenue",
            f"R${total_merchandise:,.2f}"
        )

        col2.metric(
            "Freight Revenue",
            f"R${total_freight:,.2f}"
        )

        col3.metric(
            "Total Order Value",
            f"R${total_revenue:,.2f}"
        )

        col4.metric(
            "Average Order Value",
            f"R${average_order_value:,.2f}"
        )

        st.divider()

        # ----------------------------------------------------
        # PRODUCT CATEGORY REVENUE
        # ----------------------------------------------------

        st.subheader("Revenue by Product Category")

        category_query = """
            SELECT
                COALESCE(
                    product_category_name_english,
                    'Unknown'
                ) AS category,
                SUM(item_price) AS merchandise_revenue,
                COUNT(*) AS items_sold
            FROM analytics.order_item_detail
            WHERE order_status = 'delivered'
              AND purchase_timestamp >= :start_date
              AND purchase_timestamp < :end_date
            GROUP BY 1
            ORDER BY merchandise_revenue DESC;
        """

        with engine.connect() as connection:
            categories = pd.read_sql_query(
                text(category_query),
                connection,
                params={
                    "start_date": start_date,
                    "end_date": end_date + pd.Timedelta(days=1)
                }
            )

        fig = px.bar(
            categories.head(15).sort_values(
                "merchandise_revenue"
            ),
            x="merchandise_revenue",
            y="category",
            orientation="h",
            title="Top 15 Product Categories",
            labels={
                "merchandise_revenue": "Revenue (BRL)",
                "category": "Product Category"
            },
            hover_data=["items_sold"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            categories,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # ----------------------------------------------------
        # REVENUE BY CUSTOMER STATE
        # ----------------------------------------------------

        st.subheader("Revenue by Customer State")

        state_query = """
            SELECT
                c.customer_state,
                COUNT(*) AS delivered_orders,
                SUM(o.merchandise_revenue)
                    AS merchandise_revenue,
                AVG(o.order_item_total)
                    AS average_order_value
            FROM analytics.order_summary o
            JOIN analytics.customers c
                ON o.customer_id = c.customer_id
            WHERE o.order_status = 'delivered'
              AND o.purchase_timestamp >= :start_date
              AND o.purchase_timestamp < :end_date
            GROUP BY c.customer_state
            ORDER BY merchandise_revenue DESC;
        """

        with engine.connect() as connection:
            states = pd.read_sql_query(
                text(state_query),
                connection,
                params={
                    "start_date": start_date,
                    "end_date": end_date + pd.Timedelta(days=1)
                }
            )

        fig = px.bar(
            states.sort_values("merchandise_revenue"),
            x="merchandise_revenue",
            y="customer_state",
            orientation="h",
            title="Merchandise Revenue by Customer State",
            labels={
                "merchandise_revenue": "Revenue (BRL)",
                "customer_state": "Customer State"
            },
            hover_data=[
                "delivered_orders",
                "average_order_value"
            ]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("Please select a start date and end date.")



elif page == "Customer Analysis":

    st.header("Customer Analysis")
    st.caption(
        "Explore customer purchasing behavior, RFM segmentation, "
        "and repeat-purchase retention."
    )

    # --------------------------------------------------------
    # 1. RFM SEGMENT OVERVIEW
    # --------------------------------------------------------

    st.subheader("Customer Segmentation")

    segment_query = """
        SELECT
            customer_segment,
            COUNT(*) AS customer_count,
            ROUND(
                100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
                2
            ) AS customer_percentage,
            SUM(monetary) AS total_revenue,
            AVG(monetary) AS average_customer_revenue,
            AVG(recency_days) AS average_recency_days,
            AVG(frequency) AS average_frequency
        FROM analytics.customer_segments
        GROUP BY customer_segment
        ORDER BY total_revenue DESC;
    """

    segments = load_data(segment_query)

    total_customers = segments["customer_count"].sum()
    total_segment_revenue = segments["total_revenue"].sum()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Customers Analyzed",
        f"{total_customers:,.0f}"
    )

    col2.metric(
        "Historical Merchandise Revenue",
        f"R${total_segment_revenue:,.2f}"
    )

    col3.metric(
        "Customer Segments",
        f"{len(segments):,}"
    )

    fig = px.bar(
        segments.sort_values("total_revenue"),
        x="total_revenue",
        y="customer_segment",
        orientation="h",
        title="Historical Revenue by Customer Segment",
        labels={
            "total_revenue": "Merchandise Revenue (BRL)",
            "customer_segment": "Customer Segment"
        },
        hover_data=[
            "customer_count",
            "customer_percentage",
            "average_recency_days",
            "average_frequency"
        ]
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        segments,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------------
    # 2. CUSTOMER PURCHASING FREQUENCY
    # --------------------------------------------------------

    st.subheader("Customer Purchasing Frequency")

    frequency_query = """
        SELECT
            frequency AS purchase_count,
            COUNT(*) AS customer_count,
            SUM(monetary) AS total_revenue,
            AVG(monetary) AS average_customer_revenue
        FROM analytics.customer_rfm
        GROUP BY frequency
        ORDER BY frequency;
    """

    frequency = load_data(frequency_query)

    fig = px.bar(
        frequency,
        x="purchase_count",
        y="customer_count",
        title="Customers by Number of Delivered Orders",
        labels={
            "purchase_count": "Number of Orders",
            "customer_count": "Number of Customers"
        },
        hover_data=[
            "total_revenue",
            "average_customer_revenue"
        ]
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        frequency,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------------
    # 3. COHORT RETENTION HEATMAP
    # --------------------------------------------------------

    st.subheader("Customer Cohort Retention")

    st.caption(
        "Percentage of each monthly customer cohort making "
        "a subsequent delivered purchase. Month 0 is excluded."
    )

    cohort_query = """
        SELECT
            cohort_month,
            month_number,
            cohort_size,
            retention_percentage
        FROM analytics.customer_cohort_retention
        WHERE month_number > 0
        ORDER BY cohort_month, month_number;
    """

    cohorts = load_data(cohort_query)

    if not cohorts.empty:

        cohort_matrix = cohorts.pivot(
            index="cohort_month",
            columns="month_number",
            values="retention_percentage"
        )

        cohort_sizes = (
            cohorts.groupby("cohort_month")["cohort_size"]
            .first()
        )

        cohort_matrix.index = [
            f"{month:%b %Y} (n={cohort_sizes.loc[month]:,})"
            for month in cohort_matrix.index
        ]

        fig = px.imshow(
            cohort_matrix,
            labels={
                "x": "Months Since First Purchase",
                "y": "Customer Acquisition Cohort",
                "color": "Retention (%)"
            },
            color_continuous_scale="Blues",
            aspect="auto",
            title="Monthly Customer Retention"
        )

        fig.update_traces(
            texttemplate="%{z:.2f}%",
            hovertemplate=(
                "Cohort: %{y}<br>"
                "Months Since First Purchase: %{x}<br>"
                "Retention: %{z:.2f}%"
                "<extra></extra>"
            )
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("No subsequent-month cohort activity is available.")

    st.divider()

    # --------------------------------------------------------
    # 4. CUSTOMER SEGMENT DETAILS
    # --------------------------------------------------------

    st.subheader("Customer Segment Details")

    selected_segment = st.selectbox(
        "Select a customer segment",
        segments["customer_segment"].tolist()
    )

    detail_query = """
        SELECT
            customer_segment,
            COUNT(*) AS customer_count,
            ROUND(AVG(recency_days), 2)
                AS average_recency_days,
            ROUND(AVG(frequency), 2)
                AS average_frequency,
            ROUND(AVG(monetary)::numeric, 2)
                AS average_monetary_value,
            ROUND(AVG(r_score)::numeric, 2)
                AS average_r_score,
            ROUND(AVG(f_score)::numeric, 2)
                AS average_f_score,
            ROUND(AVG(m_score)::numeric, 2)
                AS average_m_score
        FROM analytics.customer_segments
        WHERE customer_segment = :segment
        GROUP BY customer_segment;
    """

    with engine.connect() as connection:

        details = pd.read_sql_query(
            text(detail_query),
            connection,
            params={"segment": selected_segment}
        )

    st.dataframe(
        details,
        use_container_width=True,
        hide_index=True
    )


elif page == "Delivery Analysis":

    st.header("Delivery Analysis")
    st.caption(
        "Analyze delivery performance, delays, geographic "
        "differences, and customer satisfaction."
    )

    # --------------------------------------------------------
    # 1. DELIVERY PERFORMANCE KPIS
    # --------------------------------------------------------

    delivery_query = """
        SELECT
            COUNT(*) AS delivered_orders,
            COUNT(*) FILTER (
                WHERE delivered_late = FALSE
            ) AS on_time_orders,
            COUNT(*) FILTER (
                WHERE delivered_late = TRUE
            ) AS late_orders,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE delivered_late = TRUE
                ) / NULLIF(
                    COUNT(*) FILTER (
                        WHERE delivered_late IS NOT NULL
                    ), 0
                ),
                2
            ) AS late_delivery_percentage,
            ROUND(
                AVG(actual_delivery_days)::numeric,
                2
            ) AS average_delivery_days,
            ROUND(
                AVG(average_review_score)::numeric,
                2
            ) AS average_review_score
        FROM analytics.order_summary
        WHERE order_status = 'delivered';
    """

    delivery = load_data(delivery_query).iloc[0]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Delivered Orders",
        f"{delivery['delivered_orders']:,.0f}"
    )

    col2.metric(
        "Late Delivery Rate",
        f"{delivery['late_delivery_percentage']:.2f}%"
    )

    col3.metric(
        "Average Delivery Time",
        f"{delivery['average_delivery_days']:.2f} days"
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "On-Time Orders",
        f"{delivery['on_time_orders']:,.0f}"
    )

    col5.metric(
        "Late Orders",
        f"{delivery['late_orders']:,.0f}"
    )

    col6.metric(
        "Average Review Score",
        f"{delivery['average_review_score']:.2f}/5"
    )

    st.divider()

    # --------------------------------------------------------
    # 2. DELIVERY STATUS COMPARISON
    # --------------------------------------------------------

    st.subheader("Delivery Status and Customer Satisfaction")

    status_query = """
        SELECT
            CASE
                WHEN delivered_late = TRUE THEN 'Late'
                WHEN delivered_late = FALSE THEN 'On Time'
                ELSE 'Unknown'
            END AS delivery_status,
            COUNT(*) AS delivered_orders,
            ROUND(
                AVG(actual_delivery_days)::numeric,
                2
            ) AS average_delivery_days,
            ROUND(
                AVG(delivery_delay_days)::numeric,
                2
            ) AS average_delay_days,
            ROUND(
                AVG(average_review_score)::numeric,
                2
            ) AS average_review_score
        FROM analytics.order_summary
        WHERE order_status = 'delivered'
        GROUP BY 1
        ORDER BY delivered_orders DESC;
    """

    status = load_data(status_query)

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            status[status["delivery_status"] != "Unknown"],
            x="delivery_status",
            y="average_delivery_days",
            title="Average Delivery Time",
            labels={
                "delivery_status": "Delivery Status",
                "average_delivery_days": "Days"
            },
            hover_data=["delivered_orders"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        fig = px.bar(
            status[status["delivery_status"] != "Unknown"],
            x="delivery_status",
            y="average_review_score",
            title="Average Customer Review",
            labels={
                "delivery_status": "Delivery Status",
                "average_review_score": "Review Score"
            },
            hover_data=["delivered_orders"]
        )

        fig.update_yaxes(range=[0, 5])

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.dataframe(
        status,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------------
    # 3. LATE DELIVERY BY CUSTOMER STATE
    # --------------------------------------------------------

    st.subheader("Late Delivery by Customer State")

    state_query = """
        SELECT
            c.customer_state,
            COUNT(*) AS delivered_orders,
            COUNT(*) FILTER (
                WHERE o.delivered_late = TRUE
            ) AS late_orders,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE o.delivered_late = TRUE
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS late_delivery_percentage,
            ROUND(
                AVG(o.average_review_score)::numeric,
                2
            ) AS average_review_score
        FROM analytics.order_summary o
        JOIN analytics.customers c
            ON o.customer_id = c.customer_id
        WHERE o.order_status = 'delivered'
          AND o.delivered_late IS NOT NULL
        GROUP BY c.customer_state
        HAVING COUNT(*) >= 100
        ORDER BY late_delivery_percentage DESC;
    """

    states = load_data(state_query)

    fig = px.bar(
        states.sort_values("late_delivery_percentage"),
        x="late_delivery_percentage",
        y="customer_state",
        orientation="h",
        title="Late Delivery Rate by Customer State",
        labels={
            "late_delivery_percentage": "Late Deliveries (%)",
            "customer_state": "Customer State"
        },
        hover_data=[
            "delivered_orders",
            "late_orders",
            "average_review_score"
        ]
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        states,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------------
    # 4. DELIVERY STAGE ANALYSIS
    # --------------------------------------------------------

    st.subheader("Delivery Stage Analysis")

    stage_query = """
        SELECT
            CASE
                WHEN delivered_late = TRUE THEN 'Late'
                WHEN delivered_late = FALSE THEN 'On Time'
                ELSE 'Unknown'
            END AS delivery_status,
            ROUND(
                AVG(
                    EXTRACT(
                        EPOCH FROM (
                            carrier_delivery_timestamp
                            - approved_timestamp
                        )
                    ) / 86400
                )::numeric,
                2
            ) AS approval_to_carrier_days,
            ROUND(
                AVG(
                    EXTRACT(
                        EPOCH FROM (
                            customer_delivery_timestamp
                            - carrier_delivery_timestamp
                        )
                    ) / 86400
                )::numeric,
                2
            ) AS carrier_to_customer_days,
            ROUND(
                AVG(actual_delivery_days)::numeric,
                2
            ) AS total_delivery_days
        FROM analytics.orders
        WHERE order_status = 'delivered'
        GROUP BY 1
        ORDER BY delivery_status;
    """

    stages = load_data(stage_query)

    fig = px.bar(
        stages[stages["delivery_status"] != "Unknown"],
        x="delivery_status",
        y=[
            "approval_to_carrier_days",
            "carrier_to_customer_days"
        ],
        barmode="stack",
        title="Average Time Across Delivery Stages",
        labels={
            "value": "Average Days",
            "delivery_status": "Delivery Status",
            "variable": "Delivery Stage"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        stages,
        use_container_width=True,
        hide_index=True
    )



elif page == "Payment Analysis":

    st.header("Payment Analysis")
    st.caption(
        "Explore payment method distribution, transaction values, "
        "and credit card installment behavior."
    )

    # --------------------------------------------------------
    # 1. PAYMENT METHOD OVERVIEW
    # --------------------------------------------------------

    st.subheader("Payment Method Distribution")

    payment_query = """
        SELECT
            payment_type,
            COUNT(*) AS payment_records,
            COUNT(DISTINCT order_id) AS unique_orders,
            SUM(payment_value) AS total_payment_value,
            AVG(payment_value) AS average_payment_value,
            AVG(payment_installments) AS average_installments
        FROM analytics.payments
        GROUP BY payment_type
        ORDER BY total_payment_value DESC;
    """

    payments = load_data(payment_query)

    total_payment_value = payments["total_payment_value"].sum()
    total_payment_records = payments["payment_records"].sum()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Payment Value",
        f"R${total_payment_value:,.2f}"
    )

    col2.metric(
        "Payment Records",
        f"{total_payment_records:,.0f}"
    )

    col3.metric(
        "Payment Methods",
        f"{len(payments):,}"
    )

    col1, col2 = st.columns(2)

    with col1:

        fig = px.pie(
            payments,
            names="payment_type",
            values="total_payment_value",
            title="Payment Value by Method",
            hole=0.4
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        fig = px.bar(
            payments.sort_values("total_payment_value"),
            x="total_payment_value",
            y="payment_type",
            orientation="h",
            title="Total Payment Value by Method",
            labels={
                "total_payment_value": "Payment Value (BRL)",
                "payment_type": "Payment Method"
            },
            hover_data=[
                "unique_orders",
                "average_payment_value",
                "average_installments"
            ]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.dataframe(
        payments,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------------
    # 2. CREDIT CARD INSTALLMENT ANALYSIS
    # --------------------------------------------------------

    st.subheader("Credit Card Installment Analysis")

    installment_query = """
        SELECT
            payment_installments,
            COUNT(DISTINCT order_id) AS unique_orders,
            SUM(payment_value) AS total_payment_value,
            AVG(payment_value) AS average_payment_value
        FROM analytics.payments
        WHERE payment_type = 'credit_card'
        GROUP BY payment_installments
        ORDER BY payment_installments;
    """

    installments = load_data(installment_query)

    fig = px.bar(
        installments,
        x="payment_installments",
        y="unique_orders",
        title="Credit Card Orders by Number of Installments",
        labels={
            "payment_installments": "Number of Installments",
            "unique_orders": "Number of Orders"
        },
        hover_data=[
            "total_payment_value",
            "average_payment_value"
        ]
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    fig = px.line(
        installments,
        x="payment_installments",
        y="average_payment_value",
        markers=True,
        title="Average Payment Value by Installment Count",
        labels={
            "payment_installments": "Number of Installments",
            "average_payment_value": "Average Payment Value (BRL)"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        installments,
        use_container_width=True,
        hide_index=True
    )
