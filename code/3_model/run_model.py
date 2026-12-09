"""
Stadtwerke Credit Monitor - run the stress model for one or more utilities (model_spec.md Section 6).

Pipeline (docs/product_workflow.md):
    find_pages.py -> AI (prompts/extract_v2.txt) -> derive_fields.py -> check_inputs.py
    -> run_model.py (uses stress_model.py) -> dashboard

For every input file data/clean/inputs/<utility_id>.csv this script runs:
  - scenario grid      capex m = plan / 1.5 / 2 / 3  x  owner policy (status quo, full retention, no injections)
  - central case       m = 2, status quo
  - Querverbund stress only if QV0 was found and qv_direction = city_to_sw
  - option table       on the central case if it breaches 25%, else on m = 3 status quo
  - solve-for          smallest yearly injection / largest transfer share that keep the ratio >= X every year
  - tornado            central case, one assumption at a time (Table 3)
  - backtest           prior-year column -> predict the base year (only if every core field has a prior value)
  - plan-profit case   same scenario grid, but with the profit the company itself plans for next year
                       (only utilities in data/extracted/plan_profit.csv; shown next to the result, never instead)
  - peer benchmark     across all utilities run, by sample cluster (Section 6.1)
Not built yet: KfW benchmark (needs the start values of KfW group G3 from PwC, 2025, pp. 17-24).

Gate: a utility that check_inputs.py marked model_ready = no is skipped, unless --force.
Utilities in fields.STRESS_EXCLUDED (EEV, decision D3) are never run.
An unusual base year (check 6, decision D2) is shown next to the result, nothing is adjusted.
Files whose name starts with "_" (e.g. the made-up _demo_musterstadtwerk) only run with --only.

Outputs (results/model/):
    <utility_id>.json   every run with yearly paths, inputs and input status
    scenarios.csv       one row per utility x scenario
    options.csv         option table, one row per utility x option
    peers.csv           peer benchmark
    run_log.json        version, date, settings, utilities run / skipped and why

Usage:
    python code/3_model/run_model.py                              # all utilities that are model_ready
    python code/3_model/run_model.py --only r05 r07
    python code/3_model/run_model.py --only _demo_musterstadtwerk  # made-up utility of model_spec Section 8
    python code/3_model/run_model.py --force                      # also utilities with open stop flags
Python standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import statistics
from dataclasses import asdict, replace
from pathlib import Path
import sys

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from derive_fields import parse_number, unit_factor
from fields import STRESS_EXCLUDED
from stress_model import (ASSUMPTIONS, INPUT_DIR, LINES, VERSION, CannotModel, a, base_from_rows,
                          breach, project, read_input_file, summarise, time_gained)

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results" / "model"

# Settings of the runs (model_spec.md Table 3 and Table 10)
CAPEX_LADDER = [1.0, 1.5, 2.0, 3.0]          # "one step lower" in the option table
SENSITIVITY = {                               # (low, high) for the tornado, Table 3
    "tau": (0.0, 1.0), "e_new_factor": (0.5, 1.5), "m": (1.5, 3.0), "i": (0.03, 0.05),
    "L": (20, 45), "g_if_assumed": (0.05, 0.20),
}
OPTION_INJECTION_STEP = 0.01   # extra injection = 1% of total assets per year: same relative size as
                               # model_spec Table 14 (EUR 1m on EUR 100m). Our choice, confirmed 9 Dec.
OPTION_GRANT_STEP = 0.10       # g + 10 pp (Table 10)


# ---------------------------------------------------------------------------
# Runs
# ---------------------------------------------------------------------------
def policies(b):
    return [("status quo", dict(tau=b.tau0, inj=b.Inj0)),
            ("full retention", dict(tau=0.0, inj=b.Inj0)),
            ("no injections", dict(tau=b.tau0, inj=0.0))]


def capex_levels(b):
    levels = []
    if b.Capex_plan is not None and b.Capex0 > 0:
        levels.append(("plan", b.Capex_plan / b.Capex0))
    return levels + [("1.5x", 1.5), ("2x", 2.0), ("3x", 3.0)]


def run(b, name, **kw):
    path = project(b, **kw)
    return {"scenario": name, "settings": {k: v for k, v in kw.items()}, "summary": summarise(b, path), "path": path}


def scenario_grid(b):
    out = []
    for cl, m in capex_levels(b):
        for pl, kw in policies(b):
            out.append(run(b, f"{cl}, {pl}", m=m, **kw))
    return out


def plan_profit_case(b):
    """Second set of results with the company's own plan profit instead of the base-year profit (D2, D7).
    Only the profit changes; interest, depreciation, capex, grants and tau0 stay as reported."""
    p = ROOT / "data" / "extracted" / "plan_profit.csv"
    if not p.exists():
        return None
    with p.open(encoding="utf-8-sig", newline="") as f:
        r = next((r for r in csv.DictReader(f) if r["utility_id"] == b.utility_id), None)
    if r is None:
        return None
    bp = replace(b, NP0=parse_number(r["value"]) * unit_factor(r["unit"]))
    return {"plan_year": r["plan_year"], "plan_profit": bp.NP0, "reported_profit": b.NP0,
            "page_printed": r["page_printed"], "note": r["note"], "scenarios": scenario_grid(bp),
            "solve_for": solve_for(bp, a("m_central"))}


def querverbund(b):
    if b.QV0 is None or b.qv_direction != "city_to_sw":
        why = "QV0 not found" if b.QV0 is None else f"qv_direction = {b.qv_direction} (only city_to_sw is stressed)"
        return {"skipped": why}
    Q = (1 - a("tax_shield_querverbund")) * b.QV0
    return run(b, "2x, Querverbund stress", m=a("m_central"), Q=Q)


def option_case(b):
    """The case the options are tested on: central if it breaches 25%, else 3x status quo."""
    for name, m in [("2x, status quo", 2.0), ("3x, status quo", 3.0)]:
        s = summarise(b, project(b, m=m))
        if s["breach_25"]["event"] == "recovery" or not s["breach_25"]["censored"]:
            return name, m
    return None, None


def step_down(m):
    lower = [x for x in CAPEX_LADDER if x < m - 1e-9]
    return lower[-1] if lower else None


def option_table(b):
    name, m = option_case(b)
    if name is None:
        return {"case": None, "note": "no breach of 25% in the central or the 3x case: no options needed", "rows": []}
    base = summarise(b, project(b, m=m))
    opts = [("none", {}),
            (f"keep all profit (tau {b.tau0:.0%} -> 0)", dict(tau=0.0)),
            (f"injection + EUR {OPTION_INJECTION_STEP * b.A0:.1f}m/yr ({OPTION_INJECTION_STEP:.0%} of assets)",
             dict(inj=b.Inj0 + OPTION_INJECTION_STEP * b.A0))]
    lower = step_down(m)
    if lower is not None:
        opts.append((f"capex m {m:g} -> {lower:g}", dict(m=lower)))
    opts.append((f"grants g {b.g:.0%} -> {b.g + OPTION_GRANT_STEP:.0%}", dict(g=b.g + OPTION_GRANT_STEP)))
    rows = []
    for label, kw in opts:
        kw = {"m": m, **kw}
        s = summarise(b, project(b, **kw))
        gain, gain_label = time_gained(base["breach_25"], s["breach_25"]) if label != "none" else (None, "-")
        rows.append({"option": label, "breach_25": s["breach_25"]["label"], "time_gained": gain_label,
                     "time_gained_years": gain, "need_25_end": s["need_25_end"], "ratio_end": s["ratio_end"],
                     "ratio_S_end": s["ratio_S_end"], "new_debt_end": s["new_debt_end"],
                     "net_debt_ebitda_end": s["net_debt_ebitda_end"]})
    return {"case": name, "m": m, "rows": rows}


def _stays_above(b, X, **kw):
    return min(p["ratio"] for p in project(b, **kw)) >= X


def solve_for(b, m):
    """Smallest yearly injection and largest transfer share that keep ratio_t >= X in every year."""
    out = {}
    for X in LINES:
        key = f"{int(X * 100)}"
        # injection, with tau at its status-quo value
        if _stays_above(b, X, m=m, inj=0.0):
            inj = 0.0
        else:
            lo, hi = 0.0, max(1.0, 0.05 * b.A0)
            while not _stays_above(b, X, m=m, inj=hi) and hi < 10 * b.A0:
                hi *= 2
            if not _stays_above(b, X, m=m, inj=hi):
                inj = None
            else:
                for _ in range(60):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if _stays_above(b, X, m=m, inj=mid) else (mid, hi)
                inj = hi
        # transfer share, with the status-quo injection
        if not _stays_above(b, X, m=m, tau=0.0):
            tau = None
        elif _stays_above(b, X, m=m, tau=1.0):
            tau = 1.0
        else:
            lo, hi = 0.0, 1.0
            for _ in range(60):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if _stays_above(b, X, m=m, tau=mid) else (lo, mid)
            tau = lo
        out[key] = {"min_injection_per_year": inj, "max_transfer_share": tau,
                    "note": ("below the line even if the city takes nothing" if tau is None else "")}
    return {"m": m, **out}


def tornado(b):
    """Central case, one assumption at a time to its low and high value. Metric: ratio in the last year."""
    m = a("m_central")
    central = project(b, m=m)[-1]["ratio"]
    rows = []

    def row(name, lo_label, hi_label, lo_ratio, hi_ratio):
        rows.append({"assumption": name, "low": lo_label, "high": hi_label, "ratio_low": lo_ratio,
                     "ratio_high": hi_ratio, "swing_pp": abs(hi_ratio - lo_ratio) * 100})

    end = lambda **kw: project(b, m=m, **kw)[-1]["ratio"]
    lo, hi = SENSITIVITY["tau"]
    row("transfer share tau", f"{lo:.0%}", f"{hi:.0%}", end(tau=lo), end(tau=hi))
    lo, hi = SENSITIVITY["e_new_factor"]
    row("EBITDA per euro of new assets e_new", f"{lo} e", f"{hi} e", end(e_new_factor=lo), end(e_new_factor=hi))
    lo, hi = SENSITIVITY["m"]
    rows.append({"assumption": "capex multiplier m", "low": f"{lo}", "high": f"{hi}",
                 "ratio_low": project(b, m=lo)[-1]["ratio"], "ratio_high": project(b, m=hi)[-1]["ratio"]})
    rows[-1]["swing_pp"] = abs(rows[-1]["ratio_high"] - rows[-1]["ratio_low"]) * 100
    last = project(b, m=m)[-1]
    row("Sonderposten in equity", "no", "yes", last["ratio"], last["ratio_S"])
    row("injection Inj", "0", f"{2 * b.Inj0:.1f} (2 x Inj0)", end(inj=0.0), end(inj=2 * b.Inj0))
    lo, hi = SENSITIVITY["i"]
    row("interest rate i", f"{lo:.1%}", f"{hi:.1%}", end(i=lo), end(i=hi))
    lo, hi = SENSITIVITY["L"]
    row("useful life L", f"{lo} years", f"{hi} years", end(L=lo), end(L=hi))
    if b.input_status.get("grants_received") == "assumed":
        lo, hi = SENSITIVITY["g_if_assumed"]
        row("grant rate g (assumed)", f"{lo:.0%}", f"{hi:.0%}", end(g=lo), end(g=hi))
    rows.sort(key=lambda r: -r["swing_pp"])
    return {"metric": f"equity ratio {last['year']}, central case", "central": central, "rows": rows}


def backtest(rows_in, b):
    """Start from the prior-year column, feed the actual base-year capex, grants and injection,
    predict the base year (model_spec Table 10). Error split: profit, then assets."""
    try:
        bp = base_from_rows(rows_in, column="prior", utility_id=b.utility_id)
    except CannotModel as e:
        return {"skipped": str(e)}
    p = project(bp, years=1, capex_path=[b.Capex0], grants_path=[b.G0], inj=b.Inj0, tau=b.tau0)[0]
    actual = {"equity": b.E0, "assets": b.A0, "ratio": b.ratio0, "profit": b.NP0}
    E_profit_known = bp.E0 + b.NP0 - b.tau0 * max(0.0, b.NP0) + b.Inj0
    return {
        "predicted": {"equity": p["E"], "assets": p["A"], "ratio": p["ratio"], "profit": p["NP"]},
        "actual": actual, "error_pp": (p["ratio"] - b.ratio0) * 100,
        "ratio_if_profit_known": E_profit_known / p["A"],
        "ratio_if_profit_and_assets_known": E_profit_known / b.A0,
        "note": "transfer modelled with tau0 (the actual transfer is not used)",
    }


# ---------------------------------------------------------------------------
# One utility
# ---------------------------------------------------------------------------
def run_utility(path):
    rows_in = read_input_file(path)
    b = base_from_rows(rows_in)
    grid = scenario_grid(b)
    central = next(s for s in grid if s["scenario"] == "2x, status quo")
    opt = option_table(b)
    return {
        "utility_id": b.utility_id, "fiscal_year": b.fiscal_year, "cluster": b.cluster,
        "model_version": VERSION, "input_file": Path(path).name,
        "base": {**{k: v for k, v in asdict(b).items() if k not in ("input_status", "notes")},
                 "EBITDA0": b.EBITDA0, "e": b.e, "G0": b.G0, "OL0": b.OL0, "ratio0": b.ratio0,
                 "R0": b.R0(a("useful_life"))},
        "input_status": b.input_status, "notes": b.notes,
        "scenarios": grid, "central": central["summary"], "querverbund": querverbund(b),
        "options": opt, "solve_for": solve_for(b, opt.get("m") or a("m_central")),
        "plan_profit_case": plan_profit_case(b), "tornado": tornado(b), "backtest": backtest(rows_in, b),
    }


# ---------------------------------------------------------------------------
# Peers (model_spec.md Section 6.1)
# ---------------------------------------------------------------------------
PEER_METRICS = [  # (name, function on result, higher is better?)
    ("ratio_today", lambda r: r["base"]["ratio0"], True),
    ("ratio_end_central", lambda r: r["central"]["ratio_end"], True),
    ("headroom_years_20", lambda r: r["central"]["breach_20"]["headroom_years"], True),
    ("need_25_end_pct_assets", lambda r: r["central"]["need_25_end"] / r["central"]["assets_end"], False),
]


def peers(results):
    rows = []
    for name, f, higher in PEER_METRICS:
        for scope in sorted({r["cluster"] for r in results}) + ["all"]:
            group = [r for r in results if scope == "all" or r["cluster"] == scope]
            vals = [f(r) for r in group]
            order = sorted(vals, reverse=higher)
            for r, v in zip(group, vals):
                rows.append({"utility_id": r["utility_id"], "metric": name, "group": scope, "n": len(group),
                             "value": v, "median": statistics.median(vals), "min": min(vals), "max": max(vals),
                             "rank": order.index(v) + 1,
                             "censored": name == "headroom_years_20" and r["central"]["breach_20"]["censored"]})
    return rows


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def _f(x, nd=4):
    return "" if x is None else (round(x, nd) if isinstance(x, float) else x)


def write_csvs(results):
    with (OUT_DIR / "scenarios.csv").open("w", encoding="utf-8", newline="") as f:
        cols = ["utility_id", "fiscal_year", "scenario", "ratio_2030", "ratio_end", "end_year", "ratio_S_end",
                "breach_25", "breach_20", "need_25_end", "need_20_end", "net_debt_ebitda_end", "lowest_ratio",
                "lowest_ratio_year", "base_year_flag", "profit_case"]
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in results:
            runs = r["scenarios"] + ([r["querverbund"]] if "scenario" in r["querverbund"] else [])
            pc = r.get("plan_profit_case")
            cases = [(s, "reported") for s in runs] + [(s, f"own plan {pc['plan_year']}") for s in (pc["scenarios"] if pc else [])]
            for s, case in cases:
                m = s["summary"]
                w.writerow({"utility_id": r["utility_id"], "fiscal_year": r["fiscal_year"], "scenario": s["scenario"],
                            **{k: _f(m[k]) for k in cols[3:] if k not in ("breach_25", "breach_20", "base_year_flag", "profit_case")},
                            "profit_case": case,
                            "base_year_flag": "; ".join(r.get("base_year_flags", [])),
                            "breach_25": m["breach_25"]["label"], "breach_20": m["breach_20"]["label"]})
    with (OUT_DIR / "options.csv").open("w", encoding="utf-8", newline="") as f:
        cols = ["utility_id", "case", "option", "breach_25", "time_gained", "need_25_end", "ratio_end",
                "ratio_S_end", "new_debt_end", "net_debt_ebitda_end"]
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in results:
            for o in r["options"]["rows"]:
                w.writerow({"utility_id": r["utility_id"], "case": r["options"]["case"],
                            **{k: _f(o[k]) for k in cols[2:]}})
    with (OUT_DIR / "peers.csv").open("w", encoding="utf-8", newline="") as f:
        rows = peers(results)
        cols = ["utility_id", "metric", "group", "n", "value", "median", "min", "max", "rank", "censored"]
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for row in rows:
            w.writerow({k: _f(v) for k, v in row.items()})


def model_ready_map():
    p = ROOT / "data" / "clean" / "check_status.csv"
    if not p.exists():
        return None
    with p.open(encoding="utf-8", newline="") as f:
        return {r["utility_id"]: r.get("model_ready", "") for r in csv.DictReader(f)}


def base_year_flags():
    """Check 6 of check_inputs.py (decision D2): {utility_id: [message, ...]}."""
    p = ROOT / "data" / "clean" / "checks.csv"
    out = {}
    if p.exists():
        with p.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["check"] == "6_unusual_base_year" and r["result"] in ("review", "accepted"):
                    out.setdefault(r["utility_id"], []).append(r["message"])
    return out


def main():
    ap = argparse.ArgumentParser(description="Run the stress model (model_spec.md Section 6).")
    ap.add_argument("--only", nargs="*", help="utility ids (file names without .csv)")
    ap.add_argument("--force", action="store_true", help="also run utilities that are not model_ready")
    ap.add_argument("--inputs", default=str(INPUT_DIR))
    args = ap.parse_args()

    files = sorted(Path(args.inputs).glob("*.csv"))
    files = [p for p in files if p.stem in set(args.only)] if args.only else [p for p in files if not p.stem.startswith("_")]
    ready, odd_year = model_ready_map(), base_year_flags()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results, skipped = [], []
    for p in files:
        uid = p.stem
        if uid in STRESS_EXCLUDED:
            skipped.append({"utility_id": uid, "reason": STRESS_EXCLUDED[uid]})
            continue
        if not uid.startswith("_") and not args.force:
            if ready is None:
                print("warning: data/clean/check_status.csv missing - run check_inputs.py; running anyway")
            elif ready.get(uid) != "yes":
                skipped.append({"utility_id": uid, "reason": f"model_ready = {ready.get(uid, 'not checked')} "
                                "(see data/clean/review_list.csv; use --force to run anyway)"})
                continue
        try:
            r = run_utility(p)
        except CannotModel as e:
            skipped.append({"utility_id": uid, "reason": str(e)})
            continue
        if ready is not None and ready.get(uid) not in (None, "yes") and not uid.startswith("_"):
            r["warning"] = "run with --force although model_ready = no: numbers may be wrong"
        r["base_year_flags"] = odd_year.get(uid, [])
        (OUT_DIR / f"{uid}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        results.append(r)
        c = r["central"]
        print(f"{uid}: FY{r['fiscal_year']} ratio {r['base']['ratio0']:.1%} -> {c['ratio_end']:.1%} in {c['end_year']} "
              f"(central) | 25%: {c['breach_25']['label']} | 20%: {c['breach_20']['label']}"
              + (f" | assumed: {', '.join(k for k, v in r['input_status'].items() if v.startswith('assumed'))}"
                 if any(v.startswith("assumed") for v in r["input_status"].values()) else "")
              + (" | UNUSUAL BASE YEAR" if r["base_year_flags"] else ""))
        if r["plan_profit_case"]:
            pc = r["plan_profit_case"]
            c = next(s for s in pc["scenarios"] if s["scenario"] == "2x, status quo")["summary"]
            print(f"     with own plan profit {pc['plan_year']} (EUR {pc['plan_profit']:.1f}m instead of {pc['reported_profit']:.1f}m): "
                  f"{c['ratio_end']:.1%} in {c['end_year']} | 25%: {c['breach_25']['label']} | 20%: {c['breach_20']['label']}")
    for s in skipped:
        print(f"skipped {s['utility_id']}: {s['reason']}")
    if results:
        write_csvs(results)
    (OUT_DIR / "run_log.json").write_text(json.dumps({
        "script": "code/3_model/run_model.py", "model_version": VERSION,
        "run_at": dt.datetime.now().isoformat(timespec="seconds"),
        "assumptions": {k: {"value": v[0], "source": v[1]} for k, v in ASSUMPTIONS.items()},
        "sensitivity": SENSITIVITY, "option_injection_step_share_of_assets": OPTION_INJECTION_STEP,
        "utilities_run": [r["utility_id"] for r in results], "skipped": skipped,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(results)} utility file(s) to results/model/" + (" + scenarios.csv, options.csv, peers.csv" if results else ""))


if __name__ == "__main__":
    main()
