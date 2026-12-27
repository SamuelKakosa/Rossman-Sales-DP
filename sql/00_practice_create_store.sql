CREATE TABLE IF NOT EXISTS dim_store (
    store_id INTEGER PRIMARY KEY,
    store_type VARCHAR NOT NULL,
    assortment VARCHAR NOT NULL
);

INSERT INTO dim_store (store_id, store_type, assortment)
SELECT Store, StoreType, Assortment
FROM read_csv('data/cleaned/stores_cleaned.csv')
ON CONFLICT (store_id) DO NOTHING;
