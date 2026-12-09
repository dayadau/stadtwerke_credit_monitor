"""
Stadtwerke Credit Monitor - small tests behind two limitations in the report (7 Dec 2026).

Test 1  Why is our equity need lower than PwC's? Two causes, added one at a time.
Test 2  What happens to our utilities if current assets grow together with the grids?
Test 3  What happens if last year's profit is used instead of the base-year profit?

stress_model.py is not changed. Central case everywhere (2x capex, status quo).
Output: results/limitation_tests/pwc_gap.csv, utilities.csv
Run:    python3 code/4_tests/limitation_tests.py [--inputs FOLDER] [--only r02 r05 ...]
Python standard library only. No AI in this file.
"""
import argparse
import csv
from dataclasses import replace
from pathlib import Path
import sys

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from fields import STRESS_EXCLUDED
from kfw_benchmark import CAPEX, FIXED_SHARE, GROUPS, LIFE, PWC_MARKET, PWC_NEED, X, A0_MARKET
from stress_model import INPUT_DIR, CannotModel, breach, load_base, project, read_input_file

OUT = Path(__file__).resolve().parents[2] / "results" / "limitation_tests"
EXTRA_CURRENT = (1 - FIXED_SHARE) / FIXED_SHARE      # 0.25 EUR of current assets per EUR of new fixed assets


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


# --- Test 1 ----------------------------------------------------------------
def dep_new(n):
    """Depreciation on new investment in years 1..n, whole market (starts the year after)."""
    return sum(x * (n - 1 - k) / LIFE for k, x in enumerate(CAPEX[:n]))


def dep_old(n, mixed_age):
    """Depreciation on old assets in years 1..n, per EUR of book value at the start.
    Same age (first benchmark): all old assets have 20 years left -> 1/20 per year.
    Mixed age: some are new, some nearly finished. Book value is then half of the purchase cost,
    so depreciation starts at 2/20 of book value and falls to zero over 20 years."""
    if not mixed_age:
        return n / LIFE
    return sum(2 / LIFE * (1 - (t - 0.5) / LIFE) for t in range(1, n + 1))


def pwc_case(label, a0, mixed_age, current_assets_grow):
    av, out = FIXED_SHARE * a0, {"case": label, "start_assets_eur_bn": round(a0)}
    out["depreciation_2030"] = round(dep_old(6, mixed_age) * av + dep_new(6))
    out["depreciation_2035"] = round(dep_old(11, mixed_age) * av + dep_new(11))
    k = 1 + EXTRA_CURRENT if current_assets_grow else 1
    total = 0
    for g, (ratio, share) in GROUPS.items():
        need = max(0.0, max(X * (a0 / 5 + k * (share * sum(CAPEX[:n]) - dep_old(n, mixed_age) * av / 5 - share * dep_new(n)))
                            - ratio * a0 / 5 for n in range(1, 12)))
        out[f"need_group_{g}"] = round(need, 1)
        total += need
        if g == 3:
            out["group_3_share_of_investment"] = round(need / (share * sum(CAPEX[:11])), 3)
    out["need_total_2035"] = round(total, 1)
    return out


def test_pwc_gap():
    # Start size chosen so that depreciation until 2030 equals PwC's 89 bn (Tab. 1, p. 3). Equity figures are not used for this.
    a0 = (PWC_MARKET["depreciation"][2030] - dep_new(6)) / dep_old(6, True) / FIXED_SHARE
    rows = [pwc_case("1 first benchmark", A0_MARKET, False, False),
            pwc_case("2 + old assets of mixed age, size from PwC's depreciation", a0, True, False),
            pwc_case("3 + current assets grow too", a0, True, True)]
    rows.append({"case": "PwC (2025)", "start_assets_eur_bn": "not published", "depreciation_2030": 89, "depreciation_2035": 193,
                 **{f"need_group_{g}": v for g, v in PWC_NEED[2035].items()}, "group_3_share_of_investment": 0.10, "need_total_2035": 40})
    write("pwc_gap.csv", rows)
    return rows


# --- Tests 2 and 3 ---------------------------------------------------------
def result(b, path):
    return f"{100 * path[-1]['ratio']:.1f}", breach(b, path, X)["label"].split(";")[0]


def test_utilities(folder, only):
    rows = []
    for f in sorted(Path(folder).glob("r*.csv")):
        uid = f.stem
        if uid in STRESS_EXCLUDED or (only and uid not in only):
            continue
        try:
            b = load_base(uid, input_dir=folder)
        except CannotModel:
            continue
        path = project(b)
        row = dict(zip(("official_2035_pct", "official_breach_25"), result(b, path)))
        # Test 2: only the balance sheet gets bigger (no extra interest, no extra earnings)
        grown = []
        for p in path:
            assets = p["A"] + EXTRA_CURRENT * max(0.0, p["A"] - p["spare_cash"] - b.A0)
            grown.append({**p, "ratio": p["E"] / assets})
        row.update(zip(("current_assets_grow_2035_pct", "current_assets_grow_breach_25"), result(b, grown)))
        # Test 3: only the profit changes
        prior = read_input_file(f)["net_profit"].get("prior")
        if prior:
            bp = replace(b, NP0=float(prior))
            row.update(zip(("last_year_profit_2035_pct", "last_year_profit_breach_25"), result(bp, project(bp))))
        else:
            row.update(last_year_profit_2035_pct="", last_year_profit_breach_25="last year's profit not extracted")
        rows.append({"utility_id": uid, **row})
    write("utilities.csv", rows)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", default=str(INPUT_DIR))
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    for r in test_pwc_gap() + test_utilities(args.inputs, args.only):
        print(" | ".join(str(v) for v in r.values()))
