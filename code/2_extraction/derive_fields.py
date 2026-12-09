"""Derive the model inputs from the raw AI extraction (step between AI and checks).

Pipeline (docs/product_workflow.md):
    find_pages.py -> AI (prompts/extract_v2.txt) -> derive_fields.py -> check_inputs.py -> stress_model.py

The AI only COPIES numbers as printed (text, German format, unit of its table).
This script does everything else, so every number stays traceable to a page:
  1. applies your hand corrections (data/extracted/corrections.csv), if any;
  2. parses the printed numbers ("1.234,56", "(1.234)", "-") and converts them to EUR m;
  3. fills each model field by the fallback rules of docs/data_dictionary.md
     (found line -> fallback from helper fields -> not_found) and writes the rule used;
  4. works out the transfer share tau0 by rules 1-3 of docs/model_spec.md section 4.1
     (rule 4, the 90% default, is applied later in stress_model.py);
  5. flags anything a human should look at (suspicious units, profit-transfer line in
     group accounts, values found without a number, ...).

Outputs:
    data/clean/inputs/<utility_id>.csv   ONE FILE PER UTILITY, the file stress_model.py reads
                                 (decided 5 Dec): metadata rows first, then one row per field with
                                 value, prior-year value, unit, status, rule, pages, label, note,
                                 flags - everything about one utility in one place
    data/clean/inputs.csv        one row per utility (overview table, read by check_inputs.py)
    data/clean/inputs_long.csv   one row per utility x field (read by check_inputs.py)
    data/clean/derive_log.json   run date, script version, files read

Usage:
    python code/2_extraction/derive_fields.py                 # folder named in config/current_files.json
    python code/2_extraction/derive_fields.py --only r02

Status words (data_dictionary.md section 1):
    found       copied from one printed line
    calculated  built by a fallback rule (inputs named in 'rule' / 'note')
    not_found   neither works -> stress_model.py applies the default of section 2a
Python standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import re
from pathlib import Path
import sys

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from current_files import current

VERSION = "1.2"   # 7 Dec 2026: tau0 from the latest year only (decision D1)
ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# 1. Parsing printed numbers and units
# ---------------------------------------------------------------------------
_UNIT_FACTORS = [  # (regex on the normalised unit, factor to EUR m)
    (r"^(mio\.?|millionen)\s*(€|eur|euro)?$|^(€|eur)\s*mio\.?$", 1.0),
    (r"^(t|tsd\.?|tausend)\s*(€|eur|euro)$|^teur$|^t€$|^(€|eur)\s*(tsd\.?|t)$", 1e-3),
    (r"^(€|eur|euro)$", 1e-6),
]


def unit_factor(unit):
    """Factor that turns a printed amount into EUR m, or None if the unit is unknown."""
    if not unit:
        return None
    u = unit.strip().lower().replace(" ", " ")
    u = re.sub(r"^in\s+", "", u)
    for pat, f in _UNIT_FACTORS:
        if re.match(pat, u):
            return f
    return None


def parse_number(text):
    """German printed number -> float. '1.234.567,89' -> 1234567.89; '(1.234)' -> -1234;
    '-', '–' -> 0. Returns None if it cannot be read."""
    if text is None:
        return None
    s = str(text).strip().replace(" ", "").replace(" ", "")
    if s in {"", "n/a", "None"}:
        return None
    if s in {"-", "–", "—", "./.", "0"}:
        return 0.0
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    s = s.replace("−", "-").replace("–", "-")
    if s.startswith("-"):
        neg, s = (not neg), s[1:]
    s = s.rstrip("%").rstrip("€")
    if not re.fullmatch(r"\d{1,3}(\.\d{3})*(,\d+)?|\d+(,\d+)?", s):
        return None
    val = float(s.replace(".", "").replace(",", "."))
    return -val if neg else val


def has_cents(text):
    return bool(text) and bool(re.search(r",\d{2}\)?$", str(text).strip()))


# ---------------------------------------------------------------------------
# 2. A value with its audit trail
# ---------------------------------------------------------------------------
class Val:
    """One model field: current and prior-year value in EUR m (or% / text), plus where it came from."""

    def __init__(self, cur=None, prior=None, status="not_found", rule="", page_pdf=None,
                 page_printed=None, label="", note="", flags=None):
        self.cur, self.prior, self.status, self.rule = cur, prior, status, rule
        self.page_pdf, self.page_printed, self.label, self.note = page_pdf, page_printed, label, note
        self.flags = list(flags or [])

    def ok(self):
        return self.cur is not None


def from_obj(obj, name, percent=False):
    """Turn one AI value object into a Val (EUR m). Flags problems, never guesses."""
    if not obj or obj.get("status") != "found":
        note = (obj or {}).get("note", "")
        return Val(status="not_found", rule="not printed (AI: not_present)", note=note)
    cur_t, pri_t, unit = obj.get("value_current"), obj.get("value_prior"), obj.get("unit")
    flags = []
    if obj.get("_corrected"):
        flags.append("corrected by hand: " + obj["_corrected"])
    if percent:
        f = 1.0
    else:
        f = unit_factor(unit)
        if f is None and (cur_t is not None or pri_t is not None):
            flags.append(f"unknown unit '{unit}'")
        if f is not None and f != 1e-6 and (has_cents(cur_t) or has_cents(pri_t)):
            flags.append(f"unit_suspect: '{unit}' but the number has cents - probably € (check the page)")
    cur, pri = parse_number(cur_t), parse_number(pri_t)
    if cur_t is not None and cur is None:
        flags.append(f"cannot read number '{cur_t}'")
    if pri_t is not None and pri is None:
        flags.append(f"cannot read prior-year number '{pri_t}'")
    if cur is None and pri is None:
        return Val(status="not_found", rule="AI marked found but gave no readable number",
                   page_pdf=obj.get("page_pdf"), page_printed=obj.get("page_printed"),
                   label=obj.get("label") or "", note=obj.get("note", ""),
                   flags=flags + ["found_without_value: check the note, maybe enter it in corrections.csv"])
    if f is not None and not percent:
        # prior-year column may be printed in another unit (prompt v2.1: key unit_prior)
        fp = unit_factor(obj.get("unit_prior")) if obj.get("unit_prior") else f
        if fp is None:
            flags.append(f"unknown prior-year unit '{obj.get('unit_prior')}'")
            fp = f
        cur = cur * f if cur is not None else None
        pri = pri * fp if pri is not None else None
    elif not percent:
        cur = pri = None
    return Val(cur, pri, "found", f"printed line ({name})", obj.get("page_pdf"), obj.get("page_printed"),
               obj.get("label") or "", obj.get("note", ""), flags)


def items_sum(obj, name):
    """Sum of an ITEMS helper (e.g. asset groups) -> Val with status calculated."""
    if not obj or obj.get("status") != "found" or not obj.get("items"):
        return Val()
    vals = [from_obj(it, name) for it in obj["items"]]
    if not vals or any(v.cur is None for v in vals):
        return Val(flags=[f"{name}: an item could not be read"])
    cur = sum(v.cur for v in vals)
    pri = sum(v.prior for v in vals) if all(v.prior is not None for v in vals) else None
    pages = sorted({v.page_pdf for v in vals if v.page_pdf})
    labels = "; ".join(f"{v.label}" for v in vals)
    flags = [fl for v in vals for fl in v.flags]
    return Val(cur, pri, "calculated", f"sum of {name} ({len(vals)} items)", pages[0] if pages else None,
               None, labels, "", flags)


def first(*vals, fallback_note=""):
    """First Val that has a current value; otherwise not_found with all notes."""
    for v in vals:
        if v.ok():
            return v
    out = Val(rule="no printed line and no fallback worked")
    out.note = " | ".join(x.note for x in vals if x.note) or fallback_note
    out.flags = [f for v in vals for f in v.flags]
    return out


def positive(v):
    """Amounts stored as positive numbers (capex, interest, ...), sign as printed is kept in the note."""
    if v.cur is not None and v.cur < 0:
        v.cur = -v.cur
    if v.prior is not None and v.prior < 0:
        v.prior = -v.prior
    return v


# ---------------------------------------------------------------------------
# 3. Corrections by hand
# ---------------------------------------------------------------------------
CORR_COLS = ["utility_id", "section", "field", "value_current", "value_prior", "unit", "page_pdf",
             "page_printed", "label", "period_text", "reason", "checked_by", "date"]


def load_corrections(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def apply_corrections(raw, rows):
    """Overwrite the AI value object with the non-empty cells of each correction row."""
    applied = []
    for r in rows:
        if r.get("utility_id") != raw.get("utility_id"):
            continue
        sec = r.get("section") or "core"
        obj = raw.setdefault(sec, {}).setdefault(r["field"], {})
        for k in ["value_current", "value_prior", "unit", "page_pdf", "page_printed", "label", "period_text"]:
            if r.get(k, "").strip():
                obj[k] = int(r[k]) if k == "page_pdf" else r[k].strip()
        obj["status"] = "found"
        obj["_corrected"] = f"{r.get('reason', '')} ({r.get('checked_by', '')}, {r.get('date', '')})"
        applied.append(f"{sec}.{r['field']}")
    return applied


# ---------------------------------------------------------------------------
# 4. Field rules (docs/data_dictionary.md section 2)
# ---------------------------------------------------------------------------
YEAR_WORDS = {"ein": 1, "einem": 1, "zwei": 2, "drei": 3, "vier": 4, "fuenf": 5, "fünf": 5,
              "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10}


def period_years(text, fiscal_year):
    """'2026' -> 1; '2026 bis 2030' / '2026-2030' -> 5; 'bis 2030' -> 2030 - base year;
    'in den naechsten fuenf Jahren' -> 5. None if unclear."""
    if not text:
        return None
    t = str(text).lower()
    years = [int(y) for y in re.findall(r"20\d\d", t)]
    if len(years) >= 2:
        return max(years) - min(years) + 1
    if len(years) == 1:
        if re.search(r"\bbis\b", t) and fiscal_year:
            n = years[0] - int(fiscal_year)
            return n if n > 0 else None
        return 1
    m = re.search(r"(\d+)\s*jahr", t)
    if m:
        return int(m.group(1))
    for w, n in YEAR_WORDS.items():
        if re.search(rf"\b{w}\s+jahr", t):
            return n
    return None


def derive(raw, cluster_by_id):
    uid = raw.get("utility_id")
    meta = raw.get("metadata", {})
    core, hp = raw.get("core", {}), raw.get("helpers", {})
    entity = meta.get("entity_type")
    fy = meta.get("fiscal_year")
    F = {}            # field -> Val
    review = []       # utility-level flags

    def c(name, **kw):
        return from_obj(core.get(name), name, **kw)

    def h(name, **kw):
        return from_obj(hp.get(name), name, **kw)

    # --- balance sheet -------------------------------------------------------
    ta_help = h("h_total_passiva")
    if ta_help.ok():
        ta_help.rule = "printed 'Summe Passiva' (helper h_total_passiva)"
    F["total_assets"] = first(c("total_assets"), ta_help, items_sum(hp.get("h_asset_groups"), "h_asset_groups"))
    F["equity"] = first(c("equity"), items_sum(hp.get("h_equity_parts"), "h_equity_parts"))

    sp = c("special_item_grants")
    if not sp.ok():
        sp = Val(0.0, 0.0, "calculated", "no Sonderposten line -> 0 (grants netted against assets, field 3)",
                 note=sp.note, flags=sp.flags)
    F["special_item_grants"] = sp

    bd = h("h_bank_debt_maturity")
    if bd.ok():
        bd.status, bd.rule = "calculated", "Verbindlichkeitenspiegel (helper h_bank_debt_maturity)"
    F["bank_debt"] = first(c("bank_debt"), bd)

    cf = h("h_cash_fund_end")
    if cf.ok():
        cf.status, cf.rule = "calculated", "Finanzmittelfonds end of period (helper h_cash_fund_end; may include cash pool / overdrafts)"
    F["cash"] = first(c("cash"), cf)

    # --- P&L -------------------------------------------------------------------
    dsch = items_sum(hp.get("h_dep_schedule"), "h_dep_schedule")
    dcf = h("h_dep_cf")
    if dcf.ok():
        dcf.status, dcf.rule = "calculated", "cash flow statement line (helper h_dep_cf)"
    F["depreciation"] = positive(first(c("depreciation"), dsch, dcf))

    ip = h("h_interest_paid")
    if ip.ok():
        ip.status, ip.rule, ip.note = "calculated", "cash interest paid (helper h_interest_paid)", "cash interest"
    F["interest_expense"] = positive(first(c("interest_expense"), ip))
    F["interest_unwinding"] = positive(h("h_interest_unwinding"))

    np_ = c("net_profit")
    ptr = positive(h("h_profit_transferred"))
    lai = positive(h("h_loss_absorption_income"))
    transfer_form_a = None
    if np_.ok() and ptr.ok():
        if entity == "single":
            np_.cur += ptr.cur
            if np_.prior is not None and ptr.prior is not None:
                np_.prior += ptr.prior
            np_.status = "calculated"
            np_.rule = "Jahresueberschuss + profit transferred under the agreement (field 8)"
            transfer_form_a = ptr
        else:
            np_.flags.append("review: profit-transfer line in GROUP accounts - check who receives it "
                             "(city holding = transfer to city; minority of a subsidiary = not). Not added back.")
            review.append("profit_transfer_in_group_accounts")
    if np_.ok() and lai.ok():
        if entity == "single":
            np_.cur -= lai.cur
            if np_.prior is not None and lai.prior is not None:
                np_.prior -= lai.prior
            np_.status = "calculated"
            np_.rule += " - income from loss absorption (field 8)"
        else:
            np_.flags.append("review: loss-absorption income in GROUP accounts - check who pays it. Not subtracted.")
    F["net_profit"] = np_
    F["loss_absorption_income"] = lai

    # --- cash flow / investment ----------------------------------------------
    ap = positive(h("h_additions_ppe"))
    if ap.ok():
        ap.status, ap.rule, ap.note = "calculated", "Anlagenspiegel 'Zugaenge' Sachanlagen (helper)", "accrual additions, not cash"
    F["capex_ppe"] = positive(first(c("capex_ppe"), ap))
    ai = positive(h("h_additions_intangible"))
    if ai.ok():
        ai.status, ai.rule = "calculated", "Anlagenspiegel 'Zugaenge' immaterielle (helper)"
    F["capex_intangible"] = positive(first(c("capex_intangible"), ai))

    gr = positive(c("grants_received"))
    rel = positive(c("grant_release"))
    F["grant_release"] = rel
    if not gr.ok() and sp.status == "found" and sp.cur is not None and sp.prior is not None:
        delta = sp.cur - sp.prior
        if rel.ok():
            est = delta + rel.cur
            gr = Val(max(est, 0.0), None, "calculated",
                     "Sonderposten end - start + release (field 12)", sp.page_pdf, sp.page_printed, sp.label,
                     "derived from the balance sheet")
        else:
            gr = Val(max(delta, 0.0), None, "calculated", "change in Sonderposten only (field 12)",
                     sp.page_pdf, sp.page_printed, sp.label, "lower bound: release not printed")
    F["grants_received"] = gr

    inj = positive(c("owner_equity_injection"))
    if not inj.ok():
        cr = h("h_capital_reserve")
        if cr.ok() and cr.prior is not None:
            d = cr.cur - cr.prior
            inj = Val(max(d, 0.0), None, "calculated", "increase in Kapitalruecklage (field 13)", cr.page_pdf,
                      cr.page_printed, cr.label,
                      "Kapitalruecklage unchanged" if abs(d) < 1e-9 else ("Kapitalruecklage fell - set 0" if d < 0 else ""))
    F["owner_equity_injection"] = inj

    # --- city flows --------------------------------------------------------------
    qv = positive(c("city_loss_compensation"))
    qv_dir = (core.get("city_loss_compensation") or {}).get("qv_direction")
    F["city_loss_compensation"] = qv
    F["qv_direction"] = Val(qv_dir, None, "found" if qv_dir else "not_found", "AI classification",
                            note=(core.get("city_loss_compensation") or {}).get("quote") or "")

    # --- management report -----------------------------------------------------
    F["stated_equity_ratio_pct"] = c("stated_equity_ratio_pct", percent=True)
    pc = positive(c("planned_capex_next_year"))
    ptext = (core.get("planned_capex_next_year") or {}).get("period_text")
    yrs = period_years(ptext, fy)
    F["planned_capex_period_years"] = Val(yrs, None, "calculated" if yrs else "not_found",
                                          f"from period_text '{ptext}'")
    if pc.ok():
        if yrs:
            pc.cur, pc.prior = pc.cur / yrs, None
            pc.status, pc.rule = "calculated", f"printed amount / {yrs} year(s) ('{ptext}')"
        else:
            pc = Val(status="not_found", rule="planned amount found but period unclear",
                     note=f"amount printed, period_text '{ptext}'", flags=pc.flags)
    F["planned_capex_per_year"] = pc

    # --- transfer share tau0 (model_spec.md section 4.1, rules 1-3) -------------
    F["transfer_to_city"], F["tau0"] = transfer_rules(F, hp, transfer_form_a)

    # --- helper values used only by check_inputs.py (checks 1a / 1b) ------------
    F["h_total_passiva"] = h("h_total_passiva")
    F["h_provisions"] = h("h_provisions")
    F["h_liabilities_total"] = h("h_liabilities_total")

    # --- plausibility flags that need the whole set -----------------------------
    ta = F["total_assets"].cur
    if ta:
        for k in ["equity", "net_profit", "depreciation", "interest_expense", "capex_ppe", "bank_debt", "cash"]:
            v = F[k]
            if v.cur is not None and abs(v.cur) > ta:
                v.flags.append(f"larger than total assets ({v.cur:.1f} vs {ta:.1f} EUR m) - unit error?")
    if entity not in {"group", "single"}:
        review.append("entity_type missing")
    if meta.get("accounting_standard") and meta["accounting_standard"] != "HGB":
        review.append("not HGB - excluded from the main sample")

    return {"utility_id": uid, "fiscal_year": fy, "entity_type": entity, "pl_layout": meta.get("pl_layout"),
            "has_cash_flow_statement": meta.get("has_cash_flow_statement"),
            "cluster": cluster_by_id.get(uid, ""), "fields": F, "review": review}


def transfer_rules(F, hp, form_a):
    np_ = F["net_profit"]
    if not np_.ok() or np_.cur <= 0:
        msg = "net profit missing" if not np_.ok() else f"net profit <= 0 ({np_.cur:.3f} EUR m): share not defined"
        return (Val(status="not_found", rule="rule 1 not applicable", note=msg),
                Val(status="not_found", rule="-> rule 4 (90% default) in stress_model.py", note=msg))

    # Rule 1: reported (form a = profit transfer agreement, c = appropriation, b = dividend paid)
    # D1, 7 Dec 2026: only the latest year counts. The former two-year average divided the dividend
    # paid in 2024 (from the 2023 profit) by the 2024 profit and made tau0 depend on the AI model.
    pairs, used = [], None
    if form_a is not None and form_a.ok():
        used = (form_a, "profit transferred under the agreement (form a)")
        pairs = [(form_a.cur, np_.cur)]
    else:
        appr = positive(from_obj(hp.get("h_appropriation"), "h_appropriation"))
        div = positive(from_obj(hp.get("h_dividend_paid"), "h_dividend_paid"))
        if appr.ok():
            used = (appr, "appropriation of profit (form c)")
            pairs = [(appr.cur, np_.cur)]
        elif div.ok():
            used = (div, "dividend paid (form b); paid in year t from profit of t-1")
            pairs = [(div.cur, np_.prior if np_.prior is not None else np_.cur)]
    if used:
        shares = [min(max(tr / npv, 0.0), 1.0) for tr, npv in pairs if tr is not None and npv and npv > 0]
        if shares:
            src = used[0]
            tau = shares[0]
            tr = Val(src.cur, src.prior, "found", used[1], src.page_pdf, src.page_printed, src.label, src.note, src.flags)
            return tr, Val(tau, None, "reported", "rule 1: Tr0 / NP0, latest year only (D1), capped to [0, 1]")

    # Rule 2: retention stated
    ret = hp.get("h_retention_quote") or {}
    if ret.get("answer") == "y":
        return (Val(0.0, None, "found", "retention stated (h_retention_quote)", ret.get("page_pdf"),
                    ret.get("page_printed"), "", ret.get("quote") or ""),
                Val(0.0, None, "reported", "rule 2: retention stated -> 0"))

    # Rule 3: equity roll-forward, only if no other equity movements
    oth = (hp.get("h_equity_other_movements") or {}).get("answer")
    E, inj = F["equity"], F["owner_equity_injection"]
    if oth == "n" and E.ok() and E.prior is not None:
        tr = E.prior + np_.cur + (inj.cur or 0.0) - E.cur
        tau = min(max(tr / np_.cur, 0.0), 1.0)
        return (Val(max(tr, 0.0), None, "calculated", "rule 3: equity last year + NP + injection - equity this year",
                    E.page_pdf, E.page_printed, E.label, "no other equity movements (h_equity_other_movements = n)"),
                Val(tau, None, "calculated", "rule 3: roll-forward / NP0, capped to [0, 1]"))

    return (Val(status="not_found", rule="rules 1-3 failed"),
            Val(status="not_found", rule="-> rule 4 (90% default) in stress_model.py"))


# ---------------------------------------------------------------------------
# 5. Output
# ---------------------------------------------------------------------------
MODEL_FIELDS = ["total_assets", "equity", "special_item_grants", "bank_debt", "cash", "depreciation",
                "interest_expense", "net_profit", "capex_ppe", "capex_intangible", "grants_received",
                "owner_equity_injection", "transfer_to_city", "tau0", "city_loss_compensation",
                "qv_direction", "grant_release", "planned_capex_per_year", "planned_capex_period_years",
                "stated_equity_ratio_pct", "interest_unwinding", "loss_absorption_income",
                "h_total_passiva", "h_provisions", "h_liabilities_total"]


def fmt(x):
    if x is None:
        return ""
    if isinstance(x, float):
        return f"{x:.6f}".rstrip("0").rstrip(".") if x != 0 else "0"
    return str(x)


def write_outputs(results, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    wide_cols = ["utility_id", "fiscal_year", "entity_type", "pl_layout", "has_cash_flow_statement", "cluster"]
    for k in MODEL_FIELDS:
        wide_cols += [k, f"{k}_prior", f"{k}_status"]
    wide_cols += ["transfer_status", "n_flags", "review"]
    with (out_dir / "inputs.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=wide_cols)
        w.writeheader()
        for r in results:
            row = {k: r[k] for k in wide_cols[:6]}
            n_flags = 0
            for k in MODEL_FIELDS:
                v = r["fields"][k]
                row[k], row[f"{k}_prior"], row[f"{k}_status"] = fmt(v.cur), fmt(v.prior), v.status
                n_flags += len(v.flags)
            row["transfer_status"] = r["fields"]["tau0"].status if r["fields"]["tau0"].ok() else "assumed (default in model)"
            row["n_flags"], row["review"] = n_flags, "; ".join(r["review"])
            w.writerow(row)

    long_cols = ["utility_id", "field", "value_eur_m", "prior_eur_m", "status", "rule", "page_pdf",
                 "page_printed", "label", "note", "flags"]
    with (out_dir / "inputs_long.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=long_cols)
        w.writeheader()
        for r in results:
            for k in MODEL_FIELDS:
                v = r["fields"][k]
                w.writerow({"utility_id": r["utility_id"], "field": k, "value_eur_m": fmt(v.cur),
                            "prior_eur_m": fmt(v.prior), "status": v.status, "rule": v.rule,
                            "page_pdf": fmt(v.page_pdf), "page_printed": fmt(v.page_printed),
                            "label": v.label, "note": v.note, "flags": " | ".join(v.flags)})


FIELD_UNITS = {"tau0": "share", "stated_equity_ratio_pct": "%", "planned_capex_period_years": "years",
               "qv_direction": "text"}
UTILITY_COLS = ["field", "value", "prior", "unit", "status", "rule", "page_pdf", "page_printed",
                "label", "note", "flags"]
META_FIELDS = ["utility_id", "fiscal_year", "entity_type", "pl_layout", "has_cash_flow_statement", "cluster"]


def write_utility_files(results, out_dir):
    """One file per utility: data/clean/inputs/<utility_id>.csv (layout: data_dictionary.md section 1c)."""
    udir = out_dir / "inputs"
    udir.mkdir(parents=True, exist_ok=True)
    for r in results:
        with (udir / f"{r['utility_id']}.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=UTILITY_COLS)
            w.writeheader()
            for k in META_FIELDS:
                w.writerow({"field": k, "value": fmt(r.get(k)), "unit": "text", "status": "meta"})
            tau = r["fields"]["tau0"]
            w.writerow({"field": "transfer_status", "value": tau.status if tau.ok() else "assumed (default in model)",
                        "unit": "text", "status": "meta"})
            w.writerow({"field": "review", "value": "; ".join(r["review"]), "unit": "text", "status": "meta"})
            for k in MODEL_FIELDS:
                v = r["fields"][k]
                w.writerow({"field": k, "value": fmt(v.cur), "prior": fmt(v.prior),
                            "unit": FIELD_UNITS.get(k, "EUR m"), "status": v.status, "rule": v.rule,
                            "page_pdf": fmt(v.page_pdf), "page_printed": fmt(v.page_printed),
                            "label": v.label, "note": v.note, "flags": " | ".join(v.flags)})


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raw", help="folder with AI outputs; default: ai_outputs in config/current_files.json")
    ap.add_argument("--corrections", default="data/extracted/corrections.csv")
    ap.add_argument("--sample", default="data/sampling/sample_final.csv")
    ap.add_argument("--out", default="data/clean")
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    args.raw = args.raw or current("ai_outputs")
    print(f"AI outputs used: {args.raw}")

    corr_path = ROOT / args.corrections
    if not corr_path.exists():                       # create an empty template once
        corr_path.parent.mkdir(parents=True, exist_ok=True)
        with corr_path.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(CORR_COLS)
    corrections = load_corrections(corr_path)

    cluster_by_id = {}
    sample = ROOT / args.sample
    if sample.exists():
        with sample.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("report_file"):
                    cluster_by_id[Path(row["report_file"]).stem.split("_")[0]] = row.get("cluster", "")

    files = sorted((ROOT / args.raw).glob("*.json"))
    if args.only:
        files = [p for p in files if p.stem in set(args.only)]
    results, log = [], []
    for p in files:
        raw = json.loads(p.read_text(encoding="utf-8"))
        raw.setdefault("utility_id", p.stem)
        applied = apply_corrections(raw, corrections)
        r = derive(raw, cluster_by_id)
        results.append(r)
        F = r["fields"]
        flags = [(k, fl) for k in MODEL_FIELDS for fl in F[k].flags]
        print(f"{r['utility_id']}: FY{r['fiscal_year']} {r['entity_type']} | "
              f"found {sum(F[k].status == 'found' for k in MODEL_FIELDS)}, "
              f"calculated {sum(F[k].status == 'calculated' for k in MODEL_FIELDS)}, "
              f"not_found {sum(F[k].status == 'not_found' for k in MODEL_FIELDS)} | "
              f"{len(flags)} flag(s)" + (f" | corrections: {', '.join(applied)}" if applied else ""))
        for k, fl in flags:
            print(f"    {k}: {fl}")
        log.append({"utility_id": r["utility_id"], "raw_file": str(p.relative_to(ROOT)),
                    "prompt_version": raw.get("prompt_version"), "corrections_applied": applied,
                    "review": r["review"], "n_flags": len(flags)})

    if not results:
        print("No raw files found.")
        return
    out_dir = ROOT / args.out
    write_outputs(results, out_dir)
    write_utility_files(results, out_dir)
    (out_dir / "derive_log.json").write_text(json.dumps({
        "script": "code/2_extraction/derive_fields.py", "version": VERSION,
        "run_at": dt.datetime.now().isoformat(timespec="seconds"),
        "corrections_file": args.corrections, "n_corrections": len(corrections), "utilities": log,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {args.out}/inputs/<utility_id>.csv (one per utility), inputs.csv, inputs_long.csv, derive_log.json")


if __name__ == "__main__":
    main()
