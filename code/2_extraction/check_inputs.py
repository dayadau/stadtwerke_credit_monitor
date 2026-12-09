"""Automatic checks on the derived inputs (step 4a of the pipeline).

Pipeline (docs/product_workflow.md):
    find_pages.py -> AI (prompts/extract_v2.txt) -> derive_fields.py -> check_inputs.py -> stress_model.py

Runs the five checks of docs/data_dictionary.md section 3 on data/clean/inputs.csv,
collects the flags that derive_fields.py raised, and writes a review list with page
numbers so a human can confirm or fix each point in seconds.

    1a  total assets = Summe Passiva (< 0.1%)                       HGB § 266
    1b  total assets ~ equity + Sonderposten + provisions + liabilities (< 2%, rest is RAP/deferred taxes)
    2   own equity ratio vs the ratio printed in the management report (> 0.5 pp flagged)
    3   equity roll-forward: E_prior + NP + injection - transfer ~ E (> EUR 0.5m flagged)   Ohlson (1995)
    4   unit sanity: a value more than 1,000x larger or smaller than last year (EUR vs TEUR mixed up)
    5   extraction vs hand screening (worksheet in config/current_files.json): total assets (> 1%)
        and equity ratio (> 0.5 pp), only if the fiscal year is the same
    6   unusual base year (decision D2, 7 Dec 2026): loss, profit more than doubled or halved, or
        capex 50% above / a third below last year. Flag only: no value is changed, the model runs
    +   core fields missing (utility cannot be modelled -> replace by cluster reserve)
    +   flags raised by derive_fields.py (suspicious units, values larger than total assets, ...)

Severity:
    stop    the model must not use this utility until a human has looked at it
    review  a human should look at it, the model may run
    pass / skip / info

Human decisions: to accept a flag after checking it (e.g. "gap explained by the company's
own ratio definition"), add a row to data/extracted/review_decisions.csv
(utility_id, check, field, decision, reason, checked_by, date). Accepted flags no longer
block the utility, and the decision is kept as evidence. To change a value instead, use
data/extracted/corrections.csv and rerun derive_fields.py.

Outputs:
    data/clean/checks.csv        every check for every utility (result, value, expected, gap)
    data/clean/review_list.csv   only what needs a human, with page numbers
    data/clean/check_status.csv  one row per utility: counts and model_ready (yes / no)

Usage:
    python code/2_extraction/check_inputs.py
Python standard library only.
"""
import argparse
import csv
import datetime as dt
import json
from pathlib import Path
import sys

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from current_files import current

VERSION = "1.1"
ROOT = Path(__file__).resolve().parents[2]

TOL_1A = 0.001          # 0.1% of total assets
TOL_1B = 0.02           # 2%
TOL_RATIO_PP = 0.5      # percentage points
TOL_ROLL_EUR_M = 0.5    # EUR 0.5m
UNIT_JUMP = 1000.0
TOL_SCREEN_TA = 0.01    # 1%
SCREEN_ROUNDING = 0.06  # worksheet values are rounded to 0.1 EUR m
PROFIT_JUMP = 2.0       # check 6: profit more than 2x or less than 1/2 of last year (our choice)
CAPEX_JUMP = 1.5        # check 6: capex more than 1.5x or less than 1/1.5 of last year (our choice)

CORE_REQUIRED = ["total_assets", "equity", "depreciation", "interest_expense", "net_profit", "capex_ppe"]
NUMERIC = ["total_assets", "equity", "special_item_grants", "bank_debt", "cash", "depreciation",
           "interest_expense", "net_profit", "capex_ppe", "capex_intangible", "grants_received",
           "owner_equity_injection", "transfer_to_city", "city_loss_compensation", "grant_release"]
# derive_fields.py flags that block the model until reviewed
STOP_FLAG_WORDS = ["unit_suspect", "larger than total assets", "unknown unit", "cannot read"]


def num(x):
    try:
        return float(x) if x not in (None, "") else None
    except ValueError:
        return None


def de_num(x):
    """Worksheet numbers are German: '134,3' -> 134.3"""
    if x in (None, ""):
        return None
    try:
        return float(str(x).replace(".", "").replace(",", ".")) if "," in str(x) else float(x)
    except ValueError:
        return None


def load_csv(path):
    """Read a CSV written by Python (comma) or saved from Excel (semicolon, BOM)."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        head = f.readline()
        f.seek(0)
        delim = ";" if head.count(";") > head.count(",") else ","
        return list(csv.DictReader(f, delimiter=delim))


class Checker:
    def __init__(self, uid):
        self.uid, self.rows = uid, []

    def add(self, check, result, fields="", value=None, expected=None, gap=None, threshold="", msg="", page=""):
        self.rows.append({"utility_id": self.uid, "check": check, "result": result, "fields": fields,
                          "value": "" if value is None else round(value, 6),
                          "expected": "" if expected is None else round(expected, 6),
                          "gap": "" if gap is None else round(gap, 6), "threshold": threshold,
                          "message": msg, "page_pdf": page})


def run_checks(row, long_rows, screen):
    uid = row["utility_id"]
    c = Checker(uid)
    g = lambda k: num(row.get(k))
    page = {r["field"]: r["page_pdf"] for r in long_rows}

    # core fields present?
    missing = [k for k in CORE_REQUIRED if row.get(f"{k}_status") == "not_found"]
    if missing:
        c.add("core_fields", "stop", " ".join(missing),
              msg="core field(s) not found -> utility cannot be modelled; replace by the first cluster reserve "
                  "(sampling_method.md section 3) or enter the value in corrections.csv")
    else:
        c.add("core_fields", "pass", " ".join(CORE_REQUIRED))

    ta, eq = g("total_assets"), g("equity")

    # 1a
    tp = g("h_total_passiva")
    if ta is not None and tp is not None:
        gap = ta - tp
        res = "pass" if abs(gap) <= TOL_1A * max(abs(ta), 1e-9) else "stop"
        c.add("1a_assets_equal_passiva", res, "total_assets h_total_passiva", ta, tp, gap, "< 0.1%",
              "" if res == "pass" else "Aktiva and Passiva totals differ - wrong column, year or unit?",
              page.get("total_assets", ""))
    else:
        c.add("1a_assets_equal_passiva", "skip", "total_assets h_total_passiva", msg="Summe Passiva not extracted")

    # 1b
    sp, pr, li = g("special_item_grants"), g("h_provisions"), g("h_liabilities_total")
    if None not in (ta, eq, sp, pr, li):
        rhs = eq + sp + pr + li
        gap = ta - rhs
        res = "pass" if abs(gap) <= TOL_1B * ta else "review"
        c.add("1b_balance_sheet_parts", res, "total_assets equity special_item_grants h_provisions h_liabilities_total",
              ta, rhs, gap, "< 2%", "" if res == "pass" else
              "parts do not add up to total assets - a main group missing or misread (rest should only be RAP / deferred taxes)",
              page.get("equity", ""))
    else:
        c.add("1b_balance_sheet_parts", "skip", msg="provisions or liabilities total not extracted")

    # 2
    st = g("stated_equity_ratio_pct")
    if ta and eq is not None and st is not None:
        own = 100 * eq / ta
        gap = own - st
        res = "pass" if abs(gap) <= TOL_RATIO_PP else "review"
        c.add("2_equity_ratio_vs_stated", res, "equity total_assets stated_equity_ratio_pct", own, st, gap,
              "<= 0.5 pp", "" if res == "pass" else
              "own ratio differs from the printed one - check the company's definition (e.g. incl. part of the "
              "Sonderposten) in the note of stated_equity_ratio_pct", page.get("stated_equity_ratio_pct", ""))
    else:
        c.add("2_equity_ratio_vs_stated", "skip", msg="no equity ratio printed")

    # 3
    ep, np_, inj, tr = g("equity_prior"), g("net_profit"), g("owner_equity_injection"), g("transfer_to_city")
    tau_rule = row.get("tau0_status")
    if eq is not None and ep is not None and np_ is not None:
        if tau_rule == "calculated":
            c.add("3_equity_rollforward", "skip", msg="transfer was derived from this roll-forward (rule 3) - check would be circular")
        else:
            inj_ = inj or 0.0
            if tr is not None:
                expected = ep + np_ + inj_ - tr
                gap = eq - expected
                res = "pass" if abs(gap) <= TOL_ROLL_EUR_M else "review"
                c.add("3_equity_rollforward", res, "equity equity_prior net_profit owner_equity_injection transfer_to_city",
                      eq, expected, gap, "<= EUR 0.5m", "" if res == "pass" else
                      "equity does not roll forward - other equity movements, timing of the payout (dividend from "
                      "last year's profit), minority payouts, or a wrong value", page.get("equity", ""))
            else:
                implied = ep + np_ + inj_ - eq
                c.add("3_equity_rollforward", "info", "equity equity_prior net_profit owner_equity_injection", eq,
                      ep + np_ + inj_, -implied, "-",
                      f"no transfer reported; implied payout or other equity movement = {implied:.3f} EUR m")
    else:
        c.add("3_equity_rollforward", "skip", msg="prior-year equity or net profit missing")

    # 4
    jumps = []
    for k in NUMERIC:
        cur, pri = g(k), g(f"{k}_prior")
        if cur and pri and abs(pri) > 1e-9:
            ratio = abs(cur / pri)
            if ratio > UNIT_JUMP or ratio < 1 / UNIT_JUMP:
                jumps.append(k)
                c.add("4_unit_sanity", "stop", k, cur, pri, ratio, "1/1000 .. 1000x",
                      "value jumps by 1,000x or more vs last year - EUR vs TEUR mixed up?", page.get(k, ""))
    if not jumps:
        c.add("4_unit_sanity", "pass", " ".join(NUMERIC))

    # 5
    s = screen.get(uid)
    if s and ta and eq is not None:
        if str(s.get("fiscal_year", "")).strip() == str(row.get("fiscal_year", "")).strip():
            sta, sratio = de_num(s.get("total_assets_eur_m")), de_num(s.get("equity_ratio_pct"))
            if sta is not None:
                gap = ta - sta
                res = "pass" if abs(gap) <= max(TOL_SCREEN_TA * sta, SCREEN_ROUNDING) else "review"
                c.add("5_vs_screening_total_assets", res, "total_assets", ta, sta, gap, "<= 1% (min 0.06)",
                      "" if res == "pass" else "differs from the hand-screened value - group vs single accounts?",
                      page.get("total_assets", ""))
            if sratio is not None:
                own = 100 * eq / ta
                gap = own - sratio
                res = "pass" if abs(gap) <= TOL_RATIO_PP else "review"
                c.add("5_vs_screening_equity_ratio", res, "equity total_assets", own, sratio, gap, "<= 0.5 pp",
                      "" if res == "pass" else "equity ratio differs from the hand-screened value", page.get("equity", ""))
        else:
            c.add("5_vs_screening", "skip", msg=f"fiscal year differs (screening {s.get('fiscal_year')}, extraction {row.get('fiscal_year')})")
    else:
        c.add("5_vs_screening", "skip", msg="no screening row for this utility")

    # 6 unusual base year (D2): the model freezes this year until 2035, so say so next to the result
    np_pri, cx, cx_pri = g("net_profit_prior"), g("capex_ppe"), g("capex_ppe_prior")
    odd = []
    if np_ is not None and np_ <= 0:
        odd.append(("net_profit", np_, np_pri, f"loss in the base year ({np_:.2f} EUR m)"))
    elif np_ is not None and np_pri is not None and (np_pri <= 0 or not 1 / PROFIT_JUMP <= np_ / np_pri <= PROFIT_JUMP):
        odd.append(("net_profit", np_, np_pri, f"profit {np_:.2f} vs {np_pri:.2f} EUR m last year"))
    if cx and cx_pri and not 1 / CAPEX_JUMP <= cx / cx_pri <= CAPEX_JUMP:
        odd.append(("capex_ppe", cx, cx_pri, f"capex {cx:.1f} vs {cx_pri:.1f} EUR m last year"))
    for k, cur, pri, why in odd:
        c.add("6_unusual_base_year", "review", k, cur, pri, None, "profit 2x, capex 1.5x",
              f"unusual base year: {why}. Not adjusted; ask the utility for more years", page.get(k, ""))
    if not odd:
        c.add("6_unusual_base_year", "skip" if np_ is None or np_pri is None else "pass", "net_profit capex_ppe",
              msg="no prior-year profit to compare with" if np_ is None or np_pri is None else "")

    # flags from derive_fields.py
    for r in long_rows:
        for fl in [x.strip() for x in r["flags"].split("|") if x.strip()]:
            sev = "stop" if any(w in fl for w in STOP_FLAG_WORDS) else "review"
            if fl.startswith("corrected by hand"):
                sev = "info"
            c.add("derive_flag", sev, r["field"], num(r["value_eur_m"]), msg=fl, page=r["page_pdf"])
    for item in [x for x in row.get("review", "").split("; ") if x]:
        c.add("derive_review", "review", msg=item)
    return c.rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--clean", default="data/clean")
    ap.add_argument("--worksheet", help="hand-checked worksheet; default: worksheet in config/current_files.json")
    ap.add_argument("--decisions", default="data/extracted/review_decisions.csv")
    args = ap.parse_args()
    args.worksheet = args.worksheet or current("worksheet")
    print(f"Worksheet used: {args.worksheet}")
    clean = ROOT / args.clean

    inputs = load_csv(clean / "inputs.csv")
    if not inputs:
        raise SystemExit("data/clean/inputs.csv is missing - run code/2_extraction/derive_fields.py first")
    long_by_uid = {}
    for r in load_csv(clean / "inputs_long.csv"):
        long_by_uid.setdefault(r["utility_id"], []).append(r)

    screen = {}
    for r in load_csv(ROOT / args.worksheet):
        if r.get("report_file"):
            screen[Path(r["report_file"]).stem.split("_")[0]] = r

    dec_path = ROOT / args.decisions
    if not dec_path.exists():
        dec_path.parent.mkdir(parents=True, exist_ok=True)
        with dec_path.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(["utility_id", "check", "field", "decision", "reason", "checked_by", "date"])
    decisions = {(d["utility_id"], d["check"], d.get("field", "")): d for d in load_csv(dec_path)
                 if d.get("decision", "").strip().lower() == "accepted"}

    all_rows, status_rows = [], []
    for row in inputs:
        rows = run_checks(row, long_by_uid.get(row["utility_id"], []), screen)
        for r in rows:
            d = decisions.get((r["utility_id"], r["check"], r["fields"])) or decisions.get((r["utility_id"], r["check"], ""))
            if d and r["result"] in ("stop", "review"):
                r["message"] = f"ACCEPTED, {d.get('checked_by')} ({d.get('date')}): {d.get('reason')} | was: {r['message']}"
                r["result"] = "accepted"
        all_rows += rows
        cnt = {k: sum(r["result"] == k for r in rows) for k in ["pass", "stop", "review", "accepted", "skip", "info"]}
        ready = "yes" if cnt["stop"] == 0 else "no"
        status_rows.append({"utility_id": row["utility_id"], **cnt, "model_ready": ready})
        print(f"{row['utility_id']}: pass {cnt['pass']}, stop {cnt['stop']}, review {cnt['review']}, "
              f"accepted {cnt['accepted']}, skip {cnt['skip']} -> model_ready: {ready}")
        for r in rows:
            if r["result"] in ("stop", "review"):
                print(f"    [{r['result']}] {r['check']} {r['fields']}: {r['message']}"
                      + (f" (PDF p. {r['page_pdf']})" if r["page_pdf"] else ""))

    cols = ["utility_id", "check", "result", "fields", "value", "expected", "gap", "threshold", "message", "page_pdf"]
    with (clean / "checks.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(all_rows)
    with (clean / "review_list.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows([r for r in all_rows if r["result"] in ("stop", "review")])
    with (clean / "check_status.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(status_rows[0]))
        w.writeheader()
        w.writerows(status_rows)
    (clean / "check_log.json").write_text(json.dumps({
        "script": "code/2_extraction/check_inputs.py", "version": VERSION,
        "run_at": dt.datetime.now().isoformat(timespec="seconds"),
        "worksheet": args.worksheet, "decisions_file": args.decisions, "n_decisions": len(decisions),
        "tolerances": {"1a": TOL_1A, "1b": TOL_1B, "ratio_pp": TOL_RATIO_PP, "rollforward_eur_m": TOL_ROLL_EUR_M,
                       "unit_jump": UNIT_JUMP, "screen_total_assets": TOL_SCREEN_TA,
                       "profit_jump": PROFIT_JUMP, "capex_jump": CAPEX_JUMP},
    }, indent=1), encoding="utf-8")
    print(f"Wrote {args.clean}/checks.csv, review_list.csv, check_status.csv")


if __name__ == "__main__":
    main()
