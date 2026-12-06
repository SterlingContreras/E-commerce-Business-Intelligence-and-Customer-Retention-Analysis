# Brazilian E-Commerce Business Intelligence & Customer Analytics

[**Live Interactive Dashboard**](https://e-commerce-business-intelligence-and-customer-retention-analys.streamlit.app)

Explore the deployed Streamlit dashboard, featuring revenue analysis, customer segmentation, cohort retention, delivery performance, and payment analytics.

An end-to-end business intelligence project analyzing the Brazilian e-commerce marketplace using Python, PostgreSQL, SQL, and Streamlit. The project examines revenue performance, customer purchasing behavior, retention, delivery operations, seller performance, and payment trends using the Olist public dataset.

## Project Overview

This project transforms raw e-commerce transaction data into a relational analytical database and an interactive business intelligence dashboard.

The workflow includes:

- Data inspection, cleaning, and validation using Python and pandas.
- Relational data storage and analytical modeling using PostgreSQL.
- SQL analysis using joins, aggregations, common table expressions, and window functions.
- Customer segmentation using RFM analysis.
- Customer cohort retention analysis.
- Data visualization and interactive reporting using Streamlit and Plotly.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and analysis |
| pandas / NumPy | Data cleaning and transformation |
| PostgreSQL | Relational database |
| SQL | Analytical queries and database views |
| SQLAlchemy / psycopg | Python-to-PostgreSQL connectivity |
| Streamlit | Interactive dashboard |
| Plotly / Matplotlib | Data visualization |
| Git / GitHub | Version control |

## Project Structure

```text
olist-ecommerce-analytics/
├── .streamlit/
│   └── secrets.toml.example
├── data/
│   └── README.md
├── images/
│   ├── category_revenue.png
│   ├── cohort_retention_heatmap.png
│   ├── customer_segment_revenue.png
│   ├── delivery_review_comparison.png
│   ├── late_delivery_by_state.png
│   └── monthly_revenue.png
├── reports/
├── sql/
│   ├── 01_database_views.sql
│   ├── 02_revenue_analysis.sql
│   ├── 03_customer_analysis.sql
│   ├── 04_delivery_analysis.sql
│   ├── 05_seller_analysis.sql
│   └── 06_payment_analysis.sql
├── src/
│   ├── app.py
│   ├── create_visualizations.py
│   ├── data_cleaning.py
│   ├── data_inventory.py
│   └── load_to_postgres.py
├── .gitignore
├── README.md
└── requirements.txt
```

## Data Preparation

The original dataset contains approximately 1.55 million records across nine CSV files.

Data preparation included:

- Inspection of table dimensions, column types, and missing values.
- Removal of 261,831 exact duplicate geolocation records.
- Date parsing and validation.
- Standardization of column names.
- Translation of product category names.
- Primary key and referential integrity validation.
- Creation of delivery duration and delivery delay metrics.

The cleaned dataset contains approximately 1.29 million records. Missing values were handled according to their meaning rather than indiscriminately imputed. For example, missing review comments and unavailable delivery dates were preserved.

Validation reports are available in the `reports/` directory.

## Database Architecture

The project uses PostgreSQL with two schemas:

- `clean`: cleaned source tables imported from the processed CSV files.
- `analytics`: analytical views designed to simplify business analysis and dashboard queries.

Fourteen analytical views were created, including:

- Order and order-item summaries.
- Customer and product analysis views.
- Customer cohort activity and retention.
- RFM scores and customer segments.

The order summary view aggregates items, payments, and reviews separately to prevent inflated totals caused by one-to-many joins.

SQL scripts are organized by analytical subject in the `sql/` directory.

## Key Analytical Findings

### Revenue Performance

- 96,478 delivered orders generated approximately R$15.42 million in total order value.
- Merchandise revenue accounted for approximately R$13.22 million.
- Freight represented approximately 14.3% of total order value.
- The five largest product categories accounted for approximately 39.8% of merchandise revenue.
- São Paulo accounted for approximately 38.3% of merchandise revenue.

### Customer Behavior and Retention

- Approximately 97% of customers made only one purchase.
- Customers with multiple purchases had higher average cumulative spending.
- RFM analysis identified distinct customer groups based on recency, frequency, and monetary value.
- Cohort analysis revealed low subsequent-month purchasing activity across most customer cohorts.

### Delivery Performance and Customer Satisfaction

- Approximately 91.9% of delivered orders arrived on or before their estimated delivery dates.
- Late orders received an average review score of approximately 2.57, compared with 4.29 for on-time orders.
- Approximately 54.0% of reviewed late orders received low ratings, compared with 9.2% of reviewed on-time orders.
- Delivery-stage analysis showed that the largest difference between late and on-time orders occurred after carrier handoff.

These findings describe observed relationships in the dataset and should not be interpreted as proof of causation.

### Payment Behavior

- Credit cards accounted for approximately 78.3% of recorded payment value.
- Boleto payments represented approximately 17.9%.
- Installment counts and payment values were examined to understand purchasing and payment patterns.

## Interactive Dashboard


### Dashboard Screenshots

#### Executive Overview
![Executive Overview](images/dashboard_overview.png)

#### Revenue Analysis
![Revenue Analysis](images/dashboard_revenue.png)

#### Customer Analysis
![Customer Analysis](images/dashboard_customers.png)

#### Delivery Analysis
![Delivery Analysis](images/dashboard_delivery.png)

#### Payment Analysis
![Payment Analysis](images/dashboard_payments.png)


The Streamlit dashboard provides five analytical sections:

1. Executive Overview
2. Revenue Analysis
3. Customer Analysis
4. Delivery Analysis
5. Payment Analysis

It includes interactive filters, KPI summaries, customer segmentation, cohort retention, and operational visualizations.

## Visualizations

### Monthly Revenue

![Monthly Revenue](images/monthly_revenue.png)

### Revenue by Product Category

![Category Revenue](images/category_revenue.png)

### Customer Segment Revenue

![Customer Segment Revenue](images/customer_segment_revenue.png)

### Cohort Retention

![Cohort Retention](images/cohort_retention_heatmap.png)

### Delivery Performance and Reviews

![Delivery Performance](images/delivery_review_comparison.png)

### Late Delivery by State

![Late Delivery by State](images/late_delivery_by_state.png)

## Reproducing the Project

### Requirements

- Python
- PostgreSQL
- Git

### 1. Clone the repository

```bash
git clone https://github.com/SterlingContreras/E-commerce-Business-Intelligence-and-Customer-Retention-Analysis.git
cd E-commerce-Business-Intelligence-and-Customer-Retention-Analysis.git
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Obtain the dataset

Download the Brazilian E-Commerce Public Dataset by Olist from Kaggle:

https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Place the original CSV files in `data/raw/`. Refer to `data/README.md` for the expected files.

The raw and processed datasets are intentionally excluded from this repository.

### 4. Prepare the database

Create a PostgreSQL database named `olist_analytics`.

Run the data preparation scripts from the project root:

```bash
python src/data_inventory.py
python src/data_cleaning.py
python src/load_to_postgres.py
```

Execute the SQL scripts in the `sql/` directory in numerical order, using a PostgreSQL client such as pgAdmin.

### 5. Configure database credentials

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and enter your local PostgreSQL credentials.

Do not commit your actual `secrets.toml` file.

### 6. Launch the dashboard

```bash
python -m streamlit run src/app.py
```

The dashboard will open in your browser.

## Limitations

- The dataset represents a historical marketplace snapshot rather than live transactions.
- Customer retention measures observed repeat purchasing within the available dataset period.
- RFM segments use explicitly defined scoring thresholds and are descriptive, not predictive.
- Delivery and review comparisons show associations and do not establish causation.
- The project does not include live marketplace data or a production deployment.

## License and Attribution

The project code is intended to be released under the MIT License. The Olist dataset remains subject to its original terms and conditions.

Dataset: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).