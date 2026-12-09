"""
Stadtwerke Credit Monitor - KfW/PwC benchmark (model_spec.md Section 6, "KfW benchmark").

Question: if our stress model gets PwC's inputs, does it give PwC's results?
The yearly loop is project() from stress_model.py, unchanged. Only the inputs differ.

Output: results/kfw_benchmark/groups.csv, market.csv, variants.csv
Write-up: docs/kfw_benchmark.md
Run:    python3 code/4_tests/kfw_benchmark.py
Python standard library only. No AI in this file.

Source of all inputs: PwC (2025), printed page numbers.
"""
import csv
from pathlib import Path
import sys

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from stress_model import Base, project

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "kfw_benchmark"
Y0 = 2024                      # opening balance sheet = end of 2024, first model year 2025

# --- Inputs ----------------------------------------------------------------
# Investment per year 2025-2040, EUR bn. PwC prints only 5-year sums (p. 15, Tab. 3).
# The yearly values were measured from the bar heights in Abb. 1 (p. 15; 1 bn = 2.8346 pt, steps of 0.1 bn).
GRID_POWER = [8.0, 10.0, 12.7, 15.6, 18.4, 20.7, 22.1, 22.4, 21.6, 19.8, 17.3, 14.4, 11.5, 8.9, 6.8, 5.3]
HEAT = [5.1, 5.9, 6.9, 8.3, 10.0, 12.3, 15.3, 18.2, 20.9, 22.7, 23.6, 23.3, 21.9, 19.5, 16.7, 13.6]
GRID_GAS = [1.2, 0.9, 0.7, 0.5, 0.4, 0.3, 0.2, 0.2, 0.1, 0.1, 0.1, 0.1, 0.0, 0.0, 0.0, 0.0]
CAPEX = [p + h + s for p, h, s in zip(GRID_POWER, HEAT, GRID_GAS)]
GRANTS = [0.05 * (p + s) + 0.20 * h for p, h, s in zip(GRID_POWER, HEAT, GRID_GAS)]   # p. 18

FIXED_SHARE = 0.80             # fixed assets / total assets (p. 18)
GRANT_SHARE = 0.10             # Sonderposten / fixed assets (p. 18)
DEBT_SHARE = 0.45              # financial debt / total capital (p. 18)
LIFE = 20                      # years, for assets and grants (p. 18)
X = 0.25                       # equity line (p. 22)
# PwC does not print the size of the market. INFERRED: bank loans of about EUR 130 bn
# today (p. 5) divided by the 45% debt share (p. 18).
A0_MARKET = 130 / DEBT_SHARE   # = 289 EUR bn

# group: (start equity ratio, share of investment)   pp. 16-17; each group = 1/5 of the balance sheet (p. 16)
GROUPS = {1: (0.20, 0.30), 2: (0.25, 0.20), 3: (0.32, 0.20), 4: (0.39, 0.20), 5: (0.44, 0.10)}

# --- PwC results to compare with -------------------------------------------
# Equity need per group, cumulative, EUR bn: bar heights in Abb. 4 (p. 22); sums equal Tab. 6 (p. 23): 12 and 40.
PWC_NEED = {2030: {1: 8, 2: 3, 3: 1, 4: 0, 5: 0}, 2035: {1: 19, 2: 9, 3: 7, 4: 5, 5: 0}}
PWC_SHARE_2035 = {1: 0.19, 2: 0.14, 3: 0.10, 4: 0.07, 5: 0.00}          # Tab. 7 (p. 24)
PWC_MARKET = {                                                          # Tab. 1 (p. 3)
    "investment": {2030: 138, 2035: 343}, "grants": {2030: 10, 2035: 32},
    "depreciation": {2030: 89, 2035: 193}, "release_of_grants": {2030: 10, 2035: 21},
    "net_financing_need": {2030: 49, 2035: 138}}


def run_group(g, a0_market=A0_MARKET, life_new=LIFE):
    """One PwC group through our yearly loop.
    - Old assets: straight line over 20 years, so Dep0 = fixed assets / 20. Capex0 = 0, so that
      every euro of new investment adds its own depreciation (our tool normally counts only the extra).
    - PwC builds no equity from profit. Same here: profit is positive and paid out in full (tau = 1),
      so equity stays at its start value. The profit level (50) therefore has no effect."""
    ratio, share = GROUPS[g]
    A = a0_market / 5
    S = GRANT_SHARE * FIXED_SHARE * A
    b = Base(utility_id=f"PwC group {g}", fiscal_year=Y0, A0=A, E0=ratio * A, S0=S, B0=DEBT_SHARE * A, C0=0.0,
             Dep0=FIXED_SHARE * A / LIFE, Int0=0.0, NP0=50.0, Capex0=0.0, g=0.0, Inj0=0.0, tau0=1.0, R0_rep=S / LIFE)
    path = project(b, tau=1.0, inj=0.0, L=life_new, i=0.0, years=len(CAPEX),
                   capex_path=[c * share for c in CAPEX], grants_path=[x * share for x in GRANTS])
    assert all(p["NP"] > 0 for p in path) and abs(path[-1]["E"] - b.E0) < 1e-9
    return b, path


def need(b, path, year, fixed_share_constant=False):
    """Equity needed up to `year` to keep 25% (highest need on the way, like a cumulative injection)."""
    def assets(p):
        # variant: current assets grow too, so fixed assets stay 80% of the total
        return (p["A"] - (1 - FIXED_SHARE) * b.A0) / FIXED_SHARE if fixed_share_constant else p["A"]
    return max(0.0, max(X * assets(p) - b.E0 for p in path if p["year"] <= year))


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    runs = {g: run_group(g) for g in GROUPS}

    market = []
    for year in (2030, 2035):
        n = year - Y0
        def total(key):
            return sum(p[key] for _, path in runs.values() for p in path[:n])
        ours = {"investment": total("Capex"), "grants": total("G"), "depreciation": total("Dep"),
                "release_of_grants": total("Rel") + sum(b.R0_rep * n for b, _ in runs.values())}
        ours["net_financing_need"] = total("Gap")
        for k, v in ours.items():
            pwc = PWC_MARKET[k][year]
            market.append({"until": year, "item": k, "pwc_eur_bn": pwc, "model_eur_bn": round(v, 1),
                           "difference_pct": round(100 * (v / pwc - 1), 1)})
    write("market.csv", market)

    groups = []
    for year in (2030, 2035):
        for g, (b, path) in runs.items():
            v, inv = need(b, path, year), GROUPS[g][1] * sum(CAPEX[:year - Y0])
            groups.append({"until": year, "group": g, "start_equity_ratio": GROUPS[g][0], "pwc_need_eur_bn": PWC_NEED[year][g],
                           "model_need_eur_bn": round(v, 1), "model_need_share_of_investment": round(v / inv, 3),
                           "pwc_need_share_of_investment": PWC_SHARE_2035[g] if year == 2035 else ""})
    write("groups.csv", groups)

    variants = []
    def add(label, a0=A0_MARKET, life=LIFE, fixed=False):
        r = {g: run_group(g, a0, life) for g in GROUPS}
        n = [need(*r[g], 2035, fixed) for g in GROUPS]
        dep = sum(p["Dep"] for _, path in r.values() for p in path[:11])
        variants.append({"variant": label, **{f"group_{g}": round(v, 1) for g, v in zip(GROUPS, n)},
                         "total_need_2035_eur_bn": round(sum(n), 1), "depreciation_2025_2035_eur_bn": round(dep)})
    add("base: our model with PwC inputs")
    add("fixed assets stay 80% of total assets", fixed=True)
    add("smaller start balance sheet (EUR 200 bn)", a0=200)
    add("larger start balance sheet (EUR 320 bn)", a0=320)
    add("new assets last 35 years (setting of our tool)", life=35)
    variants.append({"variant": "PwC (2025)", **{f"group_{g}": v for g, v in PWC_NEED[2035].items()},
                     "total_need_2035_eur_bn": 40, "depreciation_2025_2035_eur_bn": 193})
    write("variants.csv", variants)

    for name, rows in (("MARKET", market), ("GROUPS", groups), ("VARIANTS", variants)):
        print(name)
        for r in rows:
            print("  ", " | ".join(str(v) for v in r.values()))


if __name__ == "__main__":
    main()
