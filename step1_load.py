"""Step 1: load the CPI index numbers and store them in DuckDB."""
from pathlib import Path

import duckdb
import pandas as pd

RAW = Path("C:/Users/rimas/Desktop/VUW PhD/Analytics/Data/consumers-price-index-september-2026-quarter-index-numbers.csv")
DB = Path("data/processed/cpi.duckdb")

# Keep Period as text so it stays "2026.09"
cpi = pd.read_csv(RAW, dtype={"Period": str})
cpi["year"] = cpi["Period"].str[:4].astype(int)
cpi["quarter"] = cpi["Period"].str[5:].astype(int) // 3

DB.parent.mkdir(parents=True, exist_ok=True)
with duckdb.connect(str(DB)) as con:
    con.execute("CREATE OR REPLACE TABLE cpi_index AS SELECT * FROM cpi")

    # Sanity checks
    print(con.sql("""SELECT COUNT(*) AS n_rows, MIN(Period) AS first,
                            MAX(Period) AS last FROM cpi_index"""))
    print(con.sql("""SELECT "Group", COUNT(DISTINCT Series_reference) AS n_series
                     FROM cpi_index GROUP BY "Group" ORDER BY n_series"""))
    print(con.sql("""SELECT Period, Data_value FROM cpi_index
                     WHERE Series_reference = 'CPIQ.SE9A'
                     ORDER BY Period DESC LIMIT 5"""))