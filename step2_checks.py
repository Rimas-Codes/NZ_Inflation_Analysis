"""Step 2: data quality checks on the CPI index numbers."""
from pathlib import Path

import duckdb

OUT = Path("C:/Users/rimas/Desktop/VUW PhD/Analytics/Data/outputs")
OUT.mkdir(exist_ok=True)

CHECKS = {
    "duplicates": """
        SELECT Series_reference, Period, COUNT(*) AS n
        FROM cpi_index GROUP BY ALL HAVING COUNT(*) > 1""",
    # Blank or zero values from 2006 onwards, the period we analyse
    "blank_or_zero": """
        SELECT Series_reference, Series_title_1, Period, Data_value
        FROM cpi_index
        WHERE year >= 2006 AND (Data_value IS NULL OR isnan(Data_value) OR Data_value = 0)
        ORDER BY ALL""",
    # Quarters absent between a series' first and last row since 2006
    "missing_quarters": """
        SELECT Series_reference,
               MAX(year * 4 + quarter) - MIN(year * 4 + quarter) + 1
                 - COUNT(DISTINCT Period) AS n_missing
        FROM cpi_index WHERE year >= 2006
        GROUP BY Series_reference HAVING n_missing > 0""",
    # Latest quarterly change outside the 5th-95th percentile of the
    # same quarter in the previous 10 years
    "unusual_movements": """
        WITH changes AS (
            SELECT a.Series_reference, a.Series_title_1 AS title, a.year, a.quarter,
                   100 * (a.Data_value / NULLIF(b.Data_value, 0) - 1) AS pct
            FROM cpi_index a JOIN cpi_index b
              ON a.Series_reference = b.Series_reference
             AND a.year * 4 + a.quarter = b.year * 4 + b.quarter + 1
            WHERE a.Data_value > 0 AND b.Data_value > 0
        ),
        usual AS (
            SELECT Series_reference,
                   quantile_cont(pct, 0.05) AS low,
                   quantile_cont(pct, 0.95) AS high
            FROM changes
            WHERE quarter = 3 AND year BETWEEN 2016 AND 2025
            GROUP BY Series_reference HAVING COUNT(*) = 10
        )
        SELECT title, Series_reference, ROUND(pct, 1) AS pct_change,
               ROUND(low, 1) AS usual_low, ROUND(high, 1) AS usual_high
        FROM changes JOIN usual USING (Series_reference)
        WHERE year = 2026 AND quarter = 3 AND (pct < low OR pct > high)
        ORDER BY ABS(pct) DESC""",
}

with duckdb.connect("data/processed/cpi.duckdb", read_only=True) as con:
    for name, sql in CHECKS.items():
        result = con.sql(sql).df()
        result.to_csv(OUT / f"{name}.csv", index=False)
        print(f"\n{name}: {len(result)} rows")
        print(result.head(10).to_string(index=False))