
from pathlib import Path
from getpass import getpass

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "olist_analytics"
DB_USER = "postgres"

CHUNK_SIZE = 5000


# --------------------------------------------------
# Database connection
# --------------------------------------------------

def connect_to_database():
    password = getpass("Enter your PostgreSQL password: ")

    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=DB_USER,
        password=password,
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
    )

    engine = create_engine(connection_url)

    # Verify connection
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), version();")
        ).fetchone()

        print(f"\nConnected to database: {result[0]}")
        print(f"PostgreSQL version: {result[1].split(',')[0]}")

    return engine


# --------------------------------------------------
# Load processed CSV files
# --------------------------------------------------

def load_datasets(engine):
    csv_files = sorted(PROCESSED_DIR.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files found in {PROCESSED_DIR}"
        )

    print(f"\nFound {len(csv_files)} CSV files.\n")

    # Create a dedicated schema for cleaned datasets
    with engine.begin() as connection:
        connection.execute(
            text("CREATE SCHEMA IF NOT EXISTS clean;")
        )

    results = []

    for csv_file in csv_files:
        table_name = csv_file.stem.lower()

        print(f"Loading {csv_file.name}...")

        df = pd.read_csv(
            csv_file,
            low_memory=False
        )

        original_rows = len(df)

        # Import into the clean schema
        df.to_sql(
            name=table_name,
            con=engine,
            schema="clean",
            if_exists="replace",
            index=False,
            chunksize=CHUNK_SIZE,
            method="multi",
        )

        results.append({
            "table": table_name,
            "rows_loaded": original_rows,
            "columns": len(df.columns),
        })

        print(
            f"  Loaded {original_rows:,} rows "
            f"and {len(df.columns)} columns."
        )

        del df

    return results


# --------------------------------------------------
# Validate imported tables
# --------------------------------------------------

def validate_database(engine, results):
    print("\nDATABASE VALIDATION")
    print("=" * 55)

    validation_results = []

    with engine.connect() as connection:
        for item in results:
            table_name = item["table"]

            count = connection.execute(
                text(f'SELECT COUNT(*) FROM clean."{table_name}"')
            ).scalar_one()

            validation_results.append({
                "table": table_name,
                "expected_rows": item["rows_loaded"],
                "database_rows": count,
                "match": count == item["rows_loaded"],
            })

            status = "PASS" if count == item["rows_loaded"] else "FAIL"

            print(
                f"{status}: {table_name}: "
                f"{count:,} rows"
            )

    return validation_results


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    if not PROCESSED_DIR.exists():
        raise FileNotFoundError(
            f"Processed data folder not found: {PROCESSED_DIR}"
        )

    engine = connect_to_database()

    try:
        results = load_datasets(engine)
        validation = validate_database(engine, results)

        validation_df = pd.DataFrame(validation)

        report_path = (
            PROJECT_ROOT
            / "reports"
            / "postgres_import_validation.csv"
        )

        report_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        validation_df.to_csv(report_path, index=False)

        print("\n" + "=" * 55)
        print("IMPORT SUMMARY")
        print("=" * 55)

        print(
            f"Tables imported: {len(results)}"
        )

        print(
            f"Total rows imported: "
            f"{sum(x['rows_loaded'] for x in results):,}"
        )

        print(
            f"All row counts match: "
            f"{all(x['match'] for x in validation)}"
        )

        print(f"\nValidation report saved to: {report_path}")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
