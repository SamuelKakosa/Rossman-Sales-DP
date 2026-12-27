"""Build the Rossmann DuckDB file from the project's sales and store CSVs."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb


SQL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SQL_DIR.parent


def load_database(connection, sales_csv, stores_csv):
    connection.execute((SQL_DIR / "01_create_schema.sql").read_text(encoding="utf-8"))
    connection.execute(
        """
        INSERT INTO dim_store
        SELECT Store::INTEGER, trim(StoreType), trim(Assortment),
               nullif(trim(CompetitionDistance), '')::INTEGER
        FROM read_csv(?, all_varchar = true)
        """,
        [str(stores_csv)],
    )
    connection.execute(
        """
        CREATE TEMP TABLE source_sales AS
        SELECT Store::INTEGER AS store_id, Date::DATE AS sales_date,
               Sales::BIGINT AS sales, Customers::INTEGER AS customers,
               CASE trim(Open) WHEN '0' THEN false WHEN '1' THEN true END AS is_open,
               CASE trim(Promo) WHEN '0' THEN false WHEN '1' THEN true END AS promo,
               nullif(lower(trim(StateHoliday)), '') AS state_holiday,
               CASE trim(SchoolHoliday) WHEN '0' THEN false
                   WHEN '1' THEN true END AS school_holiday
        FROM read_csv(?, all_varchar = true)
        """,
        [str(sales_csv)],
    )
    connection.execute(
        """
        INSERT INTO dim_date
        WITH bounds AS (
            SELECT min(sales_date) AS first_date, max(sales_date) AS last_date
            FROM source_sales
        )
        SELECT date_day::DATE, year(date_day),
               date_trunc('month', date_day)::DATE, date_trunc('quarter', date_day)::DATE,
               isodow(date_day), dayname(date_day)
        FROM bounds,
             LATERAL generate_series(first_date, last_date, INTERVAL '1 day') AS dates(date_day)
        """
    )
    connection.execute("INSERT INTO fact_sales SELECT * FROM source_sales")
    connection.execute("DROP TABLE source_sales")
    connection.execute((SQL_DIR / "03_create_views.sql").read_text(encoding="utf-8"))
    validation = connection.execute(
        (SQL_DIR / "04_validation.sql").read_text(encoding="utf-8")
    ).fetchall()
    failures = [(name, count) for name, count in validation if count]
    if failures:
        raise ValueError(f"Database validation failed: {failures}")
    return connection.execute(
        "SELECT count(*), count(DISTINCT store_id), min(sales_date), max(sales_date) FROM fact_sales"
    ).fetchone()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cleaned = PROJECT_ROOT / "data" / "cleaned"
    parser.add_argument("--sales", type=Path, default=cleaned / "sales_cleaned.csv")
    parser.add_argument("--stores", type=Path, default=cleaned / "stores_cleaned.csv")
    parser.add_argument("--database", type=Path, default=PROJECT_ROOT / "data" / "rossmann.duckdb")
    parser.add_argument("--replace", action="store_true", help="Replace the existing database after validation")
    args = parser.parse_args()
    for path in (args.sales, args.stores):
        if not path.is_file():
            parser.error(f"CSV file not found: {path}")
    if args.database.resolve() in (args.sales.resolve(), args.stores.resolve()):
        parser.error("The database destination must differ from the input CSVs.")
    if args.database.exists() and not args.replace:
        parser.error(f"Database already exists: {args.database}. Use --replace to rebuild it.")

    args.database.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="rossmann-build-", dir=args.database.parent) as temp_dir:
        candidate = Path(temp_dir) / args.database.name
        with duckdb.connect(str(candidate)) as connection:
            rows, stores, first_day, last_day = load_database(connection, args.sales, args.stores)
        if args.replace:
            candidate.replace(args.database)
        else:
            args.database.hardlink_to(candidate)

    print(f"Built {args.database.resolve()}")
    print(f"{rows:,} store-days across {stores:,} stores, {first_day} to {last_day}")


if __name__ == "__main__":
    main()
