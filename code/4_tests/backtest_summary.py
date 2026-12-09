"""
Summary of the one-year backtest: where does the error come from?

The backtest itself is the function backtest() in run_model.py. This script does not change it.
It prints and saves two sets:
  official  the 3 utilities of run_model.py (decision D8)
  extended  all utilities with last year's balance sheet and profit (11). Last year's capex is the only
            figure missing for the other 8, and it has no effect on a one-year forecast: the actual
            capex is fed in, and extra depreciation starts in year 2. The script checks this (see below).

Error = predicted - actual. The ratio error is split in the order used in run_model.py:
  1. profit   2. total assets   3. rest (transfer, minority interests)
naive_error_pp = the error of the simplest forecast, "the equity ratio stays as it was last year".
Total assets are split into fixed assets and all other assets (stocks, receivables, cash, accruals).

Run:    python3 code/4_tests/backtest_summary.py
Reads:  data/clean/inputs/*.csv, data/clean/backtest_fixed_assets.csv, results/model/*.json
Writes: results/backtest/by_utility.csv, results/backtest/by_group.csv
"""
import copy
import csv
import json
from statistics import mean, median
import sys
from pathlib import Path

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from run_model import backtest
from stress_model import INPUT_DIR, ROOT, base_from_rows, read_input_file
from utility_names import utilities

OUT = ROOT / "results" / "backtest"
NAMES = {uid: u["short"] for uid, u in utilities().items()}


def with_prior_capex(rows, factor):
    """Copy of the inputs with last year's capex set to factor x this year's capex."""
    rows = copy.deepcopy(rows)
    rows["capex_ppe"]["prior"] = str(float(rows["capex_ppe"]["value"]) * factor)
    return rows


def one_utility(uid, fixed):
    rows = read_input_file(INPUT_DIR / f"{uid}.csv")
    b = base_from_rows(rows)
    official = "skipped" not in backtest(rows, b)
    bt = backtest(with_prior_capex(rows, 1), b)
    # Check: last year's capex must not change the result
    assert abs(bt["error_pp"] - backtest(with_prior_capex(rows, 3), b)["error_pp"]) < 1e-9, uid
    if official:    # must equal the saved model run
        saved = json.loads((ROOT / "results" / "model" / f"{uid}.json").read_text(encoding="utf-8"))["backtest"]
        assert abs(bt["error_pp"] - saved["error_pp"]) < 1e-9, uid

    p, act = bt["predicted"], bt["actual"]
    dep_prior, A_prior = float(rows["depreciation"]["prior"]), float(rows["total_assets"]["prior"])
    fa_prior, fa_actual = fixed[uid]
    fa_pred = fa_prior + b.Capex0 - dep_prior
    other_pred, other_actual = p["assets"] - fa_pred, act["assets"] - fa_actual
    r1, r2 = bt["ratio_if_profit_known"], bt["ratio_if_profit_and_assets_known"]
    return {
        "utility_id": uid, "name": NAMES[uid], "cluster": b.cluster, "fiscal_year": b.fiscal_year,
        "set": "official" if official else "extended only",
        "ratio_predicted_pct": p["ratio"] * 100, "ratio_actual_pct": act["ratio"] * 100,
        "error_pp": bt["error_pp"], "abs_error_pp": abs(bt["error_pp"]),
        "naive_error_pp": (float(rows["equity"]["prior"]) / A_prior - act["ratio"]) * 100,
        "error_from_profit_pp": (p["ratio"] - r1) * 100, "error_from_assets_pp": (r1 - r2) * 100,
        "error_from_rest_pp": (r2 - act["ratio"]) * 100,
        "equity_predicted": p["equity"], "equity_actual": act["equity"], "equity_error": p["equity"] - act["equity"],
        "equity_error_pct": (p["equity"] / act["equity"] - 1) * 100,
        "profit_predicted": p["profit"], "profit_actual": act["profit"], "transfer_share": b.tau0,
        "assets_prior": A_prior, "assets_predicted": p["assets"], "assets_actual": act["assets"],
        "assets_error": p["assets"] - act["assets"], "assets_error_pct": (p["assets"] / act["assets"] - 1) * 100,
        "fixed_assets_error": fa_pred - fa_actual, "other_assets_error": other_pred - other_actual,
        "other_assets_share_prior_pct": (1 - fa_prior / A_prior) * 100,
    }


def group_row(label, scope, rs):
    return {"set": scope, "group": label, "n": len(rs),
            "mean_error_pp": mean(r["error_pp"] for r in rs), "mean_abs_error_pp": mean(r["abs_error_pp"] for r in rs),
            "median_abs_error_pp": median(r["abs_error_pp"] for r in rs),
            "naive_mean_abs_error_pp": mean(abs(r["naive_error_pp"]) for r in rs),
            "max_abs_error_pp": max(r["abs_error_pp"] for r in rs),
            "mean_abs_equity_error_pct": mean(abs(r["equity_error_pct"]) for r in rs),
            "mean_abs_assets_error_pct": mean(abs(r["assets_error_pct"]) for r in rs)}


def save(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})


def main():
    with (ROOT / "data" / "clean" / "backtest_fixed_assets.csv").open(encoding="utf-8", newline="") as f:
        fixed = {r["utility_id"]: (float(r["fixed_assets_prior"]), float(r["fixed_assets_actual"]))
                 for r in csv.DictReader(f)}
    rows = [one_utility(uid, fixed) for uid in sorted(fixed)]
    groups = []
    for scope, rs in (("official", [r for r in rows if r["set"] == "official"]), ("extended", rows)):
        for c in sorted({r["cluster"] for r in rs}):
            groups.append(group_row(c, scope, [r for r in rs if r["cluster"] == c]))
        groups.append(group_row("all", scope, rs))
    OUT.mkdir(parents=True, exist_ok=True)
    save("by_utility.csv", rows)
    save("by_group.csv", groups)

    print(f"{'':18}{'cluster':25}{'set':15}{'pred':>7}{'actual':>7}{'error':>7} |{'profit':>7}{'assets':>7}{'rest':>6} "
          f"|{'dE':>7}{'dE%':>7}{'dA':>7}{'dA%':>7} |{'fixed':>7}{'other':>7}")
    for r in rows:
        print(f"{r['name']:18}{r['cluster']:25}{r['set']:15}{r['ratio_predicted_pct']:7.1f}{r['ratio_actual_pct']:7.1f}"
              f"{r['error_pp']:+7.2f} |{r['error_from_profit_pp']:+7.2f}{r['error_from_assets_pp']:+7.2f}{r['error_from_rest_pp']:+6.2f} "
              f"|{r['equity_error']:+7.2f}{r['equity_error_pct']:+7.1f}{r['assets_error']:+7.2f}{r['assets_error_pct']:+7.1f} "
              f"|{r['fixed_assets_error']:+7.2f}{r['other_assets_error']:+7.2f}")
    print()
    for g in groups:
        print(f"{g['set']:10}{g['group']:26}n={g['n']:<3} mean {g['mean_error_pp']:+.2f} | mean abs {g['mean_abs_error_pp']:.2f} "
              f"| naive mean abs {g['naive_mean_abs_error_pp']:.2f} | median abs {g['median_abs_error_pp']:.2f} | max abs {g['max_abs_error_pp']:.2f} pp "
              f"| equity {g['mean_abs_equity_error_pct']:.1f}% | assets {g['mean_abs_assets_error_pct']:.1f}%")


if __name__ == "__main__":
    main()
