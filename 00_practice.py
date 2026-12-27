from pathlib import Path
import duckdb

sql = Path("sql/00_practice_create_store.sql").read_text()

with duckdb.connect("data/rossmann_practice.duckdb") as con:
    con.execute(sql)
    print(con.execute("SHOW TABLES").fetchall())
    print(con.execute("SELECT COUNT(*) FROM dim_store").fetchone()[0])

