"""Six questions about New Zealand inflation, answered from two Stats NZ files."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl
import pandas as pd
from pathlib import Path

CSV = Path("C:/Users/rimas/Desktop/VUW PhD/Analytics/Data/consumers-price-index-september-2026-quarter-index-numbers.csv")
XLSX = Path("C:/Users/rimas/Desktop/VUW PhD/Analytics/Data/consumers-price-index-september-2026-quarter.xlsx")

# ---------- Load ----------
cpi = pd.read_csv(CSV, dtype={"Period": str})
book = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)

# A table with one row per quarter and one column per price series
prices = cpi.pivot(index="Period", columns="Series_reference", values="Data_value")
prices = prices.sort_index().loc["2006.03":]
prices = prices.where(prices > 0)                 # ignore zeros
annual = (prices / prices.shift(4) - 1) * 100     # compare with a year earlier
quarterly = (prices / prices.shift(1) - 1) * 100  # compare with last quarter

names = cpi.drop_duplicates("Series_reference").set_index("Series_reference")


def series_in(level):
    """Codes for every series at one level, e.g. 'Classes'."""
    return names[names["Group"].str.contains(level)].index


# ---------- Q1. Inflation over time ----------
headline = annual["CPIQ.SE9A"].loc["2016.03":]
print("\nQ1. Annual inflation, September quarters (%)")
print(headline[headline.index.str.endswith(".09")].round(1).to_string())

# ---------- Q2. Biggest contributors (Table 7.02) ----------
group_names = {names.at[s, "Series_title_1"]: s for s in series_in("Groups for")
               if "Level 1" in names.at[s, "Group"]}
contrib = {}
for row in book["7.02"].iter_rows(values_only=True):
    cells = [c for c in row if c not in (None, "")]
    for i, cell in enumerate(cells):
        code = "CPIQ." + str(cell).strip()
        if code in group_names.values():
            contrib[names.at[code, "Series_title_1"]] = cells[i + 4]
contrib = pd.Series(contrib).sort_values(ascending=False)
print("\nQ2. Contribution to annual inflation (percentage points)")
print(contrib.round(2).to_string())

# ---------- Q3. Tradeable vs non-tradeable (Table 1) ----------
months = {"Mar": "03", "Jun": "06", "Sep": "09", "Dec": "12"}
rows, year = [], None
for c in book["1"].iter_rows(values_only=True):
    if isinstance(c[0], int):
        year = c[0]
    if year and c[1] in months:
        rows.append((f"{year}.{months[c[1]]}", c[6], c[12]))
trade = pd.DataFrame(rows, columns=["period", "Tradeable", "Non-tradeable"]).set_index("period")
print("\nQ3. Annual change (%)")
print(trade.tail(5).to_string())

# ---------- Q4. Food, housing, transport ----------
three = annual[[group_names[g] for g in ["Food", "Housing and household utilities", "Transport"]]]
three.columns = ["Food", "Housing", "Transport"]
print("\nQ4. Annual change (%)")
print(three.tail(5).round(1).to_string())

# ---------- Q5. Unusual movements this quarter ----------
# Compare September 2026 with the previous ten September quarters
past = quarterly.loc[[f"{y}.09" for y in range(2016, 2026)], series_in("Classes")]
now = quarterly.loc["2026.09", series_in("Classes")]
unusual = pd.DataFrame({"item": names.loc[now.index, "Series_title_1"], "change": now,
                        "lowest_before": past.min(), "highest_before": past.max()})
unusual = unusual[(past.count() == 10)
                  & ((now < unusual.lowest_before) | (now > unusual.highest_before))]
unusual = unusual.sort_values("change", key=abs, ascending=False).round(1)
print(f"\nQ5. {len(unusual)} classes moved outside their 10-year September range")
print(unusual.head(8).to_string(index=False))

# ---------- Q6. How widespread is inflation? ----------
classes = annual[series_in("Classes")]
print("\nQ6. Share of classes with higher prices than a year earlier")
for p in ["2022.09", "2025.09", "2026.09"]:
    values = classes.loc[p].dropna()
    print(f"  {p}: {(values > 0).mean():.0%} rising, {(values > 3).mean():.0%} up more than 3%")

# ---------- One picture for Q1 to Q4 ----------
fig, ax = plt.subplots(2, 2, figsize=(14, 8))
headline.plot(ax=ax[0, 0], title="Q1. Annual inflation (%)")
ax[0, 0].axhspan(1, 3, alpha=0.15, color="green")  # Reserve Bank 1-3% target
contrib.sort_values().plot.barh(ax=ax[0, 1], title="Q2. Contribution, year to Sep 2026 (points)")
trade.plot(ax=ax[1, 0], title="Q3. Tradeable vs non-tradeable (%)")
three.loc["2018.09":].plot(ax=ax[1, 1], title="Q4. Food, housing, transport (%)")
for a in ax.flat:
    a.set_xlabel("")
    a.set_ylabel("")
plt.tight_layout()
plt.savefig("inflation_charts.png", dpi=130)
