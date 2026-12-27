-- The builder treats any nonzero failure count as a failed load.
SELECT 'no store rows' AS check_name, (count(*) = 0)::INTEGER AS failures
FROM dim_store
UNION ALL
SELECT 'no sale rows', (count(*) = 0)::INTEGER
FROM fact_sales
UNION ALL
SELECT 'closed days with recorded activity', count(*)
FROM fact_sales
WHERE NOT is_open AND (sales <> 0 OR customers <> 0)
UNION ALL
SELECT 'invalid state holiday codes', count(*)
FROM fact_sales
WHERE state_holiday NOT IN ('0', 'a', 'b', 'c');
