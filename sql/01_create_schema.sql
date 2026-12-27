CREATE TABLE dim_store (
    store_id INTEGER PRIMARY KEY,
    store_type VARCHAR NOT NULL,
    assortment VARCHAR NOT NULL,
    competition_distance INTEGER CHECK (competition_distance >= 0)
);

CREATE TABLE dim_date (
    sales_date DATE PRIMARY KEY,
    calendar_year SMALLINT NOT NULL,
    month_start DATE NOT NULL,
    quarter_start DATE NOT NULL,
    iso_weekday TINYINT NOT NULL CHECK (iso_weekday BETWEEN 1 AND 7),
    weekday_name VARCHAR NOT NULL
);

CREATE TABLE fact_sales (
    store_id INTEGER NOT NULL REFERENCES dim_store (store_id),
    sales_date DATE NOT NULL REFERENCES dim_date (sales_date),
    sales BIGINT NOT NULL CHECK (sales >= 0),
    customers INTEGER NOT NULL CHECK (customers >= 0),
    is_open BOOLEAN NOT NULL,
    promo BOOLEAN NOT NULL,
    state_holiday VARCHAR,
    school_holiday BOOLEAN,
    PRIMARY KEY (store_id, sales_date)
);
