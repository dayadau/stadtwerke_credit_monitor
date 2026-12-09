"""
Stadtwerke Credit Monitor - extra numbers for dashboard v3 (8 Dec 2026, after the independent AI review).

Reads   data/clean/inputs/rXX.csv, results/model/rXX.json ("just enough" results)
Writes  results/dashboard_extras.json     (results/model/ is not changed)
Run:    python3 code/5_dashboard/dashboard_extras.py  (after run_model.py, before build_dashboard.py)

Per utility, all for the city as today unless stated:
  cost_keep   what the city receives less until 2035 if the company keeps just enough profit
  cost_inj    what the city pays in on top of today until 2035, if it pays in just enough
  flat_keep   share of profit to keep if profit stays at the base-year level (above 1 = even all of it is too little)
  two_step    only if the ratio starts below 25%: equity in the first year, then per year, to stay at 25%
  last_year   every scenario again with last year's profit instead of the base-year profit
No AI in this file.
"""
import json
from dataclasses import replace
import sys
from pathlib import Path

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from run_model import ROOT, _stays_above, capex_levels, policies
from stress_model import CannotModel, a, breach, load_base, project, read_input_file

X = 0.25


def project_first_then(b, m, first, then):
    """Ratios with one equity payment in year 1 and another one in every later year.
    Same steps as stress_model.project(); checked against it in main() with first = then."""
    L, i, R0, B0 = a("useful_life"), a("i_new"), b.R0(a("useful_life")), b.B0 or 0.0
    A_op, E, S, D, XC, extra, extra_g, out = b.A0, b.E0, b.S0, 0.0, 0.0, 0.0, 0.0, []
    for t in range(1, a("horizon_end") - b.fiscal_year + 1):
        inj, Capex = (first if t == 1 else then), m * b.Capex0
        G, Dep, Rel = b.g * Capex, b.Dep0 + extra / L, extra_g / L
        NP = b.EBITDA0 + b.e * a("e_new_factor") * ((A_op - b.A0) - (S - b.S0)) - Dep + Rel - max(0.0, b.Int0 + i * D)
        Tr = b.tau0 * max(0.0, NP)
        net = D - XC + Capex - G - (NP + Dep - R0 - Rel - Tr) - inj
        D = max(net, -B0)
        XC = D - net
        E, S, A_op = E + NP - Tr + inj, S + G - R0 - Rel, A_op + Capex - Dep
        extra, extra_g = extra + Capex - b.Capex0, extra_g + G - b.g * b.Capex0
        out.append(E / (A_op + XC))
    return out


def smallest(ok, hi):
    lo = 0.0
    while not ok(hi):
        hi *= 2
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    return hi


def extras(uid, res):
    b, m, q = load_base(uid), res["solve_for"]["m"], res["solve_for"]["25"]
    now = project(b, m=m)
    paid = lambda path: sum(p["Tr"] for p in path)
    k, out = q["max_transfer_share"], {"m": m, "profit_2035": now[-1]["NP"]}
    if k is not None and b.tau0 > k:
        out["cost_keep"] = paid(now) - paid(project(b, m=m, tau=k))
    if q["min_injection_per_year"] > b.Inj0:
        out["cost_inj"] = (q["min_injection_per_year"] - b.Inj0) * len(now)
    if k is not None and b.NP0 > 0:
        # total assets do not depend on profit here (no spare cash in these cases), so this is plain arithmetic
        out["flat_keep"] = max(0.0, max((X * p["A"] - b.E0 - p["t"] * b.Inj0) / (p["t"] * b.NP0) for p in now))
    if b.ratio0 < X:
        first = max(0.0, X * now[0]["A"] - now[0]["E"] + b.Inj0)
        then = smallest(lambda y: min(project_first_then(b, m, first + 1e-9, y)) >= X - 1e-12, 0.05 * b.A0)
        out["two_step"] = {"first": first, "then": then, "total": first + then * (len(now) - 1)}
    prior = read_input_file(ROOT / "data/clean/inputs" / f"{uid}.csv")["net_profit"].get("prior")
    if prior:
        bp = replace(b, NP0=float(prior))
        out["last_year"] = {"profit": bp.NP0, "b25": {f"{cl}, {pl}": breach(bp, project(bp, m=mm, **kw), X)["year"]
                                                       for cl, mm in capex_levels(bp) for pl, kw in policies(bp)}}
    # check of the copied loop against the official model
    for x in (b.Inj0, b.Inj0 + 1):
        assert all(abs(r - p["ratio"]) < 1e-9 for r, p in zip(project_first_then(b, m, x, x), project(b, m=m, inj=x)))
    return out


if __name__ == "__main__":
    res = {}
    for f in sorted((ROOT / "results/model").glob("r[0-9][0-9].json")):
        try:
            res[f.stem] = extras(f.stem, json.loads(f.read_text(encoding="utf-8")))
        except CannotModel:
            continue
    (ROOT / "results/dashboard_extras.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"results/dashboard_extras.json written: {len(res)} utilities, copied loop equals the model in all of them")
