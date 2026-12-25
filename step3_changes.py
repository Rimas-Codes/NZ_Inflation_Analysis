"""Step 3: calculate CPI changes and reconcile them with Tables 2.02 and 2.03."""
from pathlib import Path

import duckdb
import openpyxl
import pandas as pd

XLSX = Path("C:/Users/rimas/Desktop/VUW PhD/Analytics/Data/consumers-price-index-september-2026-quarter.xlsx")
PERIODS = ["2025.09", "2025.12", "2026.03", "2026.06", "2026.09"]
Path("outputs").mkdir(exist_ok=True)

with duckdb.connect("data/processed/cpi.duckdb", read_only=True) as con:
    index = con.sql("SELECT Series_reference, Period, Data_value FROM cpi_index").df()

wide = index.pivot(index="Period", columns="Series_reference", values="Data_value")
wide = wide.sort_index()
# One row per quarter, so 1 row back = last quarter, 4 rows back = last year
recent = wide.loc["2006.03":]
changes = {
    "quarterly": ("2.02", (recent / recent.shift(1) - 1) * 100),
    "annual": ("2.03", (recent / recent.shift(4) - 1) * 100),
}

book = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
rows = []
for measure, (sheet, calc) in changes.items():
    for cells in book[sheet].iter_rows(values_only=True):
        if len(cells) < 11 or not str(cells[1]).startswith("SE9"):
            continue
        series = "CPIQ." + cells[1].strip()
        # Published values sit in columns C, E, G, I and K
        for period, published in zip(PERIODS, cells[2:11:2]):
            if series in calc and isinstance(published, (int, float)):
                rows.append((measure, str(cells[0]).strip(), series, period,
                             round(calc.at[period, series], 1), published))

recon = pd.DataFrame(rows, columns=["measure", "title", "series", "period",
                                    "calculated", "published"])
recon["difference"] = (recon["calculated"] - recon["published"]).round(1)
recon.to_csv("outputs/reconciliation.csv", index=False)

gaps = recon[recon["difference"] != 0]
print(f"Compared {len(recon)} values: {len(recon) - len(gaps)} match exactly, "
      f"{len(gaps)} differ")
print(f"Largest difference: {recon['difference'].abs().max()} points")
print(recon[(recon.series == "CPIQ.SE9A") & (recon.period == "2026.09")].to_string(index=False))
print(gaps.head(15).to_string(index=False))