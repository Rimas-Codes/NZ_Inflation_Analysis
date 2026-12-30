"""Step 5: tradeable vs non-tradeable inflation, and how widespread price rises are."""
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl
import pandas as pd

XLSX = Path("C:/Users/rimas/Desktop/VUW PhD/Analytics/Data/consumers-price-index-september-2026-quarter.xlsx")
Path("outputs").mkdir(exist_ok=True)
book = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)

# 1. Tradeable vs non-tradeable annual change (Table 1)
months = {"Mar": "03", "Jun": "06", "Sep": "09", "Dec": "12"}
rows, year = [], None
for c in book["1"].iter_rows(values_only=True):
    if isinstance(c[0], int):
        year = c[0]
    if year and c[1] in months:
        rows.append((f"{year}.{months[c[1]]}", c[6], c[12], c[18]))
trade = pd.DataFrame(rows, columns=["period", "tradeable", "non_tradeable", "all_groups"])
trade.to_csv("outputs/tradeables.csv", index=False)
print("Annual % change\n", trade.tail(5).to_string(index=False))

ax = trade.set_index("period").plot(figsize=(10, 4), title="Annual CPI change (%)")
ax.set_xlabel("")
plt.tight_layout()
plt.savefig("outputs/tradeables.png", dpi=150)

# 2. Breadth: share of classes with annual price rises, same quarter each year
with duckdb.connect("data/processed/cpi.duckdb", read_only=True) as con:
    breadth = con.sql("""
        WITH changes AS (
            SELECT a.year, 100 * (a.Data_value / b.Data_value - 1) AS pct
            FROM cpi_index a JOIN cpi_index b
              ON a.Series_reference = b.Series_reference
             AND b.year = a.year - 1 AND b.quarter = a.quarter
            WHERE a."Group" = 'CPI Level 3 Classes for New Zealand'
              AND a.quarter = 3 AND a.year >= 2019
              AND a.Data_value > 0 AND b.Data_value > 0
        )
        SELECT year, COUNT(*) AS classes,
               ROUND(100 * AVG((pct > 0)::INT), 1) AS pct_rising,
               ROUND(100 * AVG((pct > 3)::INT), 1) AS pct_above_3
        FROM changes GROUP BY year ORDER BY year""").df()
breadth.to_csv("outputs/breadth.csv", index=False)
print("\nClasses, September quarters\n", breadth.to_string(index=False))
