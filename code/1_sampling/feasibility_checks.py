"""Feasibility checks for the Stadtwerke Credit Monitor.

Reads data/clean/feasibility_extraction.csv, converts units to EUR million,
computes equity ratio and self-financing coverage, and compares the computed
equity ratio with the ratio stated in the Lagebericht.
"""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data" / "clean" / "feasibility_extraction.csv"
OUT = ROOT / "data" / "clean" / "feasibility_ratios.csv"

TO_MIO = {"EUR": 1e-6, "TEUR": 1e-3, "Mio EUR": 1.0}

def to_mio(value, unit):
    if not value or unit not in TO_MIO:
        return None
    try:
        return float(value) * TO_MIO[unit]
    except ValueError:
        return None  # ranges like "750-1000" stay unparsed

data = defaultdict(dict)
for row in csv.DictReader(SRC.open(encoding="utf-8")):
    key = (row["utility"], row["fiscal_year"], row["gaap"])
    if row["field"] == "stated_equity_ratio":
        data[key]["stated_ratio"] = float(row["value"]) if row["value"] else None
    else:
        data[key][row["field"]] = to_mio(row["value"], row["unit"])

rows = []
for (utility, year, gaap), d in data.items():
    eq, ta = d.get("equity"), d.get("total_assets")
    cf, capex = d.get("operating_cf"), d.get("capex")
    ratio = round(100 * eq / ta, 2) if eq and ta else None
    coverage = round(cf / capex, 2) if cf and capex else None
    stated = d.get("stated_ratio")
    diff = round(ratio - stated, 2) if ratio is not None and stated is not None else None
    flag = "" if diff is None else ("CHECK" if abs(diff) > 0.5 else "ok")
    rows.append(dict(utility=utility, fiscal_year=year, gaap=gaap,
                     equity_mio=eq and round(eq, 1), total_assets_mio=ta and round(ta, 1),
                     equity_ratio_pct=ratio, stated_ratio_pct=stated, diff_pp=diff, flag=flag,
                     op_cf_mio=cf and round(cf, 1), capex_mio=capex and round(capex, 1),
                     cf_capex_coverage=coverage))

with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

for r in rows:
    print(r)
