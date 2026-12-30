"""Step 4: which groups drive inflation? Recalculate and check Table 7.01."""
from pathlib import Path

import duckdb
import openpyxl
import pandas as pd

XLSX = Path("C:/Users/rimas/Desktop/VUW PhD/Analytics/Data/consumers-price-index-september-2026-quarter.xlsx")
Path("outputs").mkdir(exist_ok=True)

with duckdb.connect("data/processed/cpi.duckdb", read_only=True) as con:
    index = con.sql("""SELECT Series_reference, Period, Data_value FROM cpi_index
                       WHERE year >= 2024""").df()
    groups = con.sql("""SELECT DISTINCT Series_reference FROM cpi_index
                        WHERE "Group" = 'CPI Level 1 Groups for New Zealand'""").df()
wide = index.pivot(index="Period", columns="Series_reference", values="Data_value")
level1 = set(groups["Series_reference"])

book = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)


def read_table(sheet):
    """Return {series: (title, weight, % change, pp contribution)} for the 11 groups."""
    table = {}
    for cells in book[sheet].iter_rows(values_only=True):
        values = [c for c in cells if c not in (None, "")]
        pos = next((i for i, v in enumerate(values) if str(v).startswith("SE9")), None)
        if pos is None or "CPIQ." + values[pos].strip() not in level1:
            continue
        weight, change, _points, contribution = values[pos + 1:pos + 5]
        table["CPIQ." + values[pos].strip()] = (
            str(values[0]).strip(), weight, change, contribution)
    return table


quarterly, annual = read_table("7.01"), read_table("7.02")
all_prev = wide.at["2026.06", "CPIQ.SE9A"] / wide.at["2024.12", "CPIQ.SE9A"]

rows = []
for series, (title, weight, _change, published) in quarterly.items():
    move = (wide.at["2026.09", series] - wide.at["2026.06", series]) / wide.at["2024.12", series]
    calculated = weight * move / all_prev
    rows.append((title, weight, calculated, published, annual[series][3]))

result = pd.DataFrame(rows, columns=["group", "weight_pct", "quarter_calc",
                                     "quarter_published", "annual_published"])
result["difference"] = result["quarter_calc"] - result["quarter_published"]
result = result.sort_values("annual_published", ascending=False).round(3)
result.to_csv("outputs/contributions.csv", index=False)

print(result.to_string(index=False))
print(f"\nGroups: {len(result)}, total weight: {result.weight_pct.sum():.2f}%")
print(f"Sum of annual contributions: {result.annual_published.sum():.2f} points")
print(f"Largest quarterly difference: {result.difference.abs().max():.3f} points")
