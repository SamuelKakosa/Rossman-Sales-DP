-- A missing store-date contributes no sale and no opening observation.
-- The store/month grid makes a wholly missing month visible.
CREATE VIEW v_store_month AS
WITH calendar_months AS (
    SELECT DISTINCT
        month_start, quarter_start, calendar_year,
        day(last_day(month_start)) AS expected_days
    FROM dim_date
), observed AS (
    SELECT
        f.store_id,
        d.month_start,
        count(*) AS recorded_days,
        count(*) FILTER (WHERE f.is_open) AS open_days,
        sum(f.sales) AS total_sales,
        sum(f.customers) AS total_customers
    FROM fact_sales f
    JOIN dim_date d USING (sales_date)
    GROUP BY f.store_id, d.month_start
)
SELECT
    s.store_id,
    s.store_type,
    m.calendar_year,
    m.quarter_start,
    m.month_start,
    m.expected_days,
    coalesce(o.recorded_days, 0) AS recorded_days,
    coalesce(o.open_days, 0) AS open_days,
    coalesce(o.recorded_days, 0) = m.expected_days AS has_full_coverage,
    o.total_sales,
    o.total_customers,
    o.total_sales / nullif(o.open_days, 0) AS sales_per_open_day,
    o.total_customers / nullif(o.open_days, 0) AS customers_per_open_day,
    o.total_sales / nullif(o.total_customers, 0) AS sales_per_customer
FROM dim_store s
CROSS JOIN calendar_months m
LEFT JOIN observed o USING (store_id, month_start);

-- Benchmark fully recorded store-months with at least one open day.
-- The peer median excludes the current store. The percentile includes it.
CREATE VIEW v_store_month_benchmark AS
SELECT
    store_id,
    store_type,
    month_start,
    open_days,
    sales_per_open_day,
    count(*) OVER same_type_month - 1 AS peer_count,
    median(sales_per_open_day) OVER (
        PARTITION BY store_type, month_start
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
        EXCLUDE CURRENT ROW
    ) AS peer_median_sales_per_open_day,
    cume_dist() OVER (
        PARTITION BY store_type, month_start
        ORDER BY sales_per_open_day
    ) AS low_end_percentile
FROM v_store_month
WHERE has_full_coverage AND open_days > 0
WINDOW same_type_month AS (PARTITION BY store_type, month_start);

-- Each row compares promo and non-promo open days within the same
-- store, calendar month and weekday. Keep day counts for eligibility checks.
CREATE VIEW v_store_promo_month_weekday AS
SELECT
    f.store_id,
    d.month_start,
    d.iso_weekday,
    d.weekday_name,
    count(*) FILTER (WHERE f.promo) AS promo_days,
    count(*) FILTER (WHERE NOT f.promo) AS no_promo_days,
    avg(f.sales) FILTER (WHERE f.promo) AS promo_sales_per_day,
    avg(f.sales) FILTER (WHERE NOT f.promo) AS no_promo_sales_per_day,
    avg(f.customers) FILTER (WHERE f.promo) AS promo_customers_per_day,
    avg(f.customers) FILTER (WHERE NOT f.promo) AS no_promo_customers_per_day,
    sum(f.sales) FILTER (WHERE f.promo)
        / nullif(sum(f.customers) FILTER (WHERE f.promo), 0) AS promo_sales_per_customer,
    sum(f.sales) FILTER (WHERE NOT f.promo)
        / nullif(sum(f.customers) FILTER (WHERE NOT f.promo), 0) AS no_promo_sales_per_customer
FROM fact_sales f
JOIN dim_date d USING (sales_date)
JOIN v_store_month m USING (store_id, month_start)
WHERE f.is_open AND d.iso_weekday BETWEEN 1 AND 5 AND m.has_full_coverage
GROUP BY f.store_id, d.month_start, d.iso_weekday, d.weekday_name;
