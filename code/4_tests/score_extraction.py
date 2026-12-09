"""Score AI extraction against the hand-labelled gold set.

    python3 code/4_tests/score_extraction.py                    # all models in data/extracted/raw/
    python3 code/4_tests/score_extraction.py --models <slug> <slug>

Inputs
    data/gold/gold_labels.csv          your labels (copy of gold_labels_TEMPLATE.csv)
    data/extracted/raw/<model>/rXX.json  output of code/2_extraction/extract_llm.py
Outputs
    results/extraction/scores_long.csv   one row per model x utility x field, with error type
    results/extraction/summary.csv       accuracy per model (all / model-critical fields) + cost
    results/extraction/summary.md        same, readable, plus error-type counts

Scoring rules (fixed before seeing any model output, 6 Dec 2026)
    Numbers are compared after converting to EUR (EUR=1, TEUR/T€=1,000, Mio=1,000,000).
    A value is CORRECT if |model - gold| <= 0.5 * one unit of the gold's printed unit
    (so 1.234 T€ vs 1.234.000 € is still correct; only the unit check flags it).
    Outcome per field:
      correct           status and current-year value match (prior year scored separately)
      missed            gold has a value, model says not_present / empty
      invented          gold says not_present, model returns a value
      wrong             both have a value, values differ -> error_type:
        unit_x1000        numbers differ by a factor of 1,000 or 1,000,000 (EUR vs TEUR mix-up)
        year_swap         model current = gold prior (wrong year column)
        sign              same absolute value, opposite sign
        other_line        anything else (wrong line, group vs single, wrong definition...)
    Pages: page_ok = model page_pdf == gold page_pdf (reported, not part of 'correct').
    Unit field: unit_ok = same unit family as printed (reported, not part of 'correct').
    ITEMS fields: gold value_current may list several values separated by ';'
      -> correct if the multiset of EUR values matches.
    Text fields (y/n): compare answer_yn.  Metadata: case-insensitive string match.
    Added 6 Dec (after labelling, before any model output):
      gold status 'unclear' (you were not sure) -> not scored, like a blank label;
      optional column unit_prior (gold) / key unit_prior (model) when the prior-year
      column is printed in another unit (e.g. current year in EUR, Vorjahr in TEUR).
"""
import argparse, csv, json, math, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from fields import METADATA, CORE, HELPERS, TEXT_FIELDS, MODEL_CRITICAL  # noqa: E402

GOLD = ROOT / "data" / "gold" / "gold_labels.csv"
RAW = ROOT / "data" / "extracted" / "raw"
OUT = ROOT / "results" / "extraction"
ITEM_FIELDS = {"h_asset_groups", "h_equity_parts", "h_dep_schedule"}
PCT_FIELDS = {"stated_equity_ratio_pct"}


# ---------- parsing ----------
def unit_factor(unit):
    if unit is None:
        return None
    u = str(unit).lower().replace(" ", "")
    if u in ("", "-"):
        return None
    if u.startswith("mio") or "mio" in u:
        return 1e6
    if u.startswith("t€") or u.startswith("teur") or u == "t":
        return 1e3
    if "€" in u or "eur" in u:
        return 1.0
    if "%" in u:
        return 1.0
    return None


def parse_de(x):
    """German printed number -> float. '1.234.567,89' -> 1234567.89; '(1.234)' -> -1234."""
    if x is None:
        return None
    s = str(x).strip().replace("−", "-").replace("\xa0", "").replace(" ", "")
    if s in ("", "-", "–", "null", "None"):
        return None
    neg = s.startswith("(") and s.endswith(")") or s.startswith("-") or s.endswith("-")
    s = s.strip("()").strip("-").replace("€", "").replace("%", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?|\d+(,\d+)?", s):
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", s):      # English format slipped in
        s = s.replace(",", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v


def to_eur(value, unit, field):
    v = parse_de(value)
    if v is None:
        return None
    if field in PCT_FIELDS:
        return v
    f = unit_factor(unit)
    return v * f if f else v          # unknown unit -> keep raw, unit_ok will flag it


def tol(unit, field):
    if field in PCT_FIELDS:
        return 0.051
    f = unit_factor(unit) or 1.0
    return 0.5 * f + 0.011            # half of the last printed unit (plus cent rounding)


# ---------- comparison ----------
def classify(m_cur, m_pri, g_cur, g_pri, t):
    if m_cur is None:
        return "wrong", "missing_current"
    if abs(m_cur - g_cur) <= t:
        return "correct", ""
    if g_cur != 0 and m_cur != 0:
        r = abs(m_cur / g_cur)
        for k in (1e3, 1e6):
            if math.isclose(r, k, rel_tol=1e-3) or math.isclose(r, 1 / k, rel_tol=1e-3):
                return "wrong", "unit_x1000"
    if g_pri is not None and abs(m_cur - g_pri) <= t:
        return "wrong", "year_swap"
    if abs(abs(m_cur) - abs(g_cur)) <= t:
        return "wrong", "sign"
    return "wrong", "other_line"


def score_value(field, g, m):
    """g: gold row dict; m: model value object (dict) or None."""
    if (g.get("status") or "").strip() == "unclear":      # you were not sure -> not scored
        return {"outcome": "unlabelled", "error_type": "gold_unclear",
                "gold_value": g.get("value_current", ""), "model_value": (m or {}).get("value_current")}
    g_found = (g.get("status") or "").strip() != "not_present"
    g_has = bool((g.get("value_current") or "").strip())
    m = m or {}
    m_found = m.get("status") == "found" and m.get("value_current") not in (None, "")
    res = {"gold_value": g.get("value_current", ""), "gold_unit": g.get("unit", ""),
           "model_value": m.get("value_current"), "model_unit": m.get("unit"),
           "gold_page": g.get("page_pdf", ""), "model_page": m.get("page_pdf"),
           "error_type": "", "prior_ok": "", "page_ok": "", "unit_ok": ""}
    if not g_found or not g_has:
        res["outcome"] = "correct" if not m_found else "invented"
        if not g_found and not m_found:
            res["outcome"] = "correct"
        elif g_found and not g_has:
            res["outcome"] = "unlabelled"      # you left it blank -> not scored
        return res
    if not m_found:
        res["outcome"] = "missed"
        return res
    t = tol(g.get("unit"), field)
    g_cur = to_eur(g["value_current"], g.get("unit"), field)
    g_upri = g.get("unit_prior") or g.get("unit")        # prior-year column can have its own unit
    m_upri = m.get("unit_prior") or m.get("unit")
    g_pri = to_eur(g.get("value_prior"), g_upri, field)
    m_cur = to_eur(m.get("value_current"), m.get("unit"), field)
    m_pri = to_eur(m.get("value_prior"), m_upri, field)
    res["outcome"], res["error_type"] = classify(m_cur, m_pri, g_cur, g_pri, t)
    if g_pri is not None:
        res["prior_ok"] = m_pri is not None and abs(m_pri - g_pri) <= tol(g_upri, field)
    if str(g.get("page_pdf", "")).strip():
        res["page_ok"] = str(m.get("page_pdf")) == str(g["page_pdf"]).strip()
    if field not in PCT_FIELDS and (g.get("unit") or "").strip():
        res["unit_ok"] = unit_factor(m.get("unit")) == unit_factor(g.get("unit"))
    return res


def score_items(field, g, m):
    res = score_value(field, {**g, "value_current": (g.get("value_current") or "").split(";")[0],
                              "value_prior": ""}, None)
    g_vals = [x for x in (g.get("value_current") or "").split(";") if x.strip()]
    m = m or {}
    items = m.get("items") or []
    m_vals = [to_eur(i.get("value_current"), i.get("unit"), field) for i in items]
    m_vals = sorted(v for v in m_vals if v is not None)
    res.update(gold_value=g.get("value_current", ""),
               model_value=";".join(str(i.get("value_current")) for i in items),
               model_unit=";".join(str(i.get("unit")) for i in items), error_type="")
    if (g.get("status") or "").strip() == "not_present":
        res["outcome"] = "correct" if not m_vals else "invented"; return res
    if (g.get("status") or "").strip() == "unclear":
        res["outcome"], res["error_type"] = "unlabelled", "gold_unclear"; return res
    if not g_vals:
        res["outcome"] = "unlabelled"; return res
    if not m_vals:
        res["outcome"] = "missed"; return res
    g_e = sorted(to_eur(v, g.get("unit"), field) for v in g_vals)
    t = tol(g.get("unit"), field)
    ok = len(g_e) == len(m_vals) and all(abs(a - b) <= t for a, b in zip(g_e, m_vals))
    res["outcome"] = "correct" if ok else "wrong"
    res["error_type"] = "" if ok else ("item_count" if len(g_e) != len(m_vals) else "other_line")
    return res


def score_text(field, g, m):
    m = m or {}
    ga = (g.get("answer_yn") or g.get("value_current") or "").strip().lower()
    ma = (m.get("answer") or "").strip().lower()
    out = {"gold_value": ga, "model_value": ma, "gold_page": g.get("page_pdf", ""),
           "model_page": m.get("page_pdf"), "error_type": "", "prior_ok": "", "page_ok": "",
           "unit_ok": "", "gold_unit": "", "model_unit": ""}
    if (g.get("status") or "").strip() == "unclear":
        ga = ""
    out["outcome"] = "unlabelled" if not ga else ("correct" if ga == ma else "wrong")
    if out["outcome"] == "wrong":
        out["error_type"] = "yn_flip"
    return out


def score_meta(field, g, val):
    ga = (g.get("value_current") or g.get("answer_yn") or "").strip().lower()
    ma = str(val or "").strip().lower()
    return {"gold_value": ga, "model_value": ma, "outcome": "unlabelled" if not ga else
            ("correct" if ga == ma else "wrong"), "error_type": "" if ga == ma else "meta_mismatch",
            "prior_ok": "", "page_ok": "", "unit_ok": "", "gold_unit": "", "model_unit": "",
            "gold_page": "", "model_page": ""}


# ---------- main ----------
def load_gold():
    if not GOLD.exists():
        sys.exit(f"{GOLD} not found - copy gold_labels_TEMPLATE.csv and fill it in.")
    gold = {}
    with open(GOLD, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            gold[(r["utility_id"].strip(), r["field"].strip())] = r
    return gold


def cost_of(model_dir):
    p = model_dir / "run_log.csv"
    if not p.exists():
        return None, None
    cost, toks = 0.0, 0
    with open(p, encoding="utf-8") as f:
        last = {}
        first = f.readline(); f.seek(0)
        names = None if first.startswith("timestamp_utc") else \
            ["timestamp_utc", "model", "utility_id", "prompt_sha12", "status", "prompt_tokens",
             "completion_tokens", "cost_usd", "seconds", "note"]   # old log without header row
        for r in csv.DictReader(f, fieldnames=names):
            if r.get("status") != "ok":
                continue                           # failed calls cost nothing / have no output
            last[r["utility_id"]] = r              # latest successful call per utility
    for r in last.values():
        try: cost += float(r["cost_usd"] or 0)
        except ValueError: pass
        try: toks += int(r["prompt_tokens"] or 0) + int(r["completion_tokens"] or 0)
        except ValueError: pass
    return round(cost, 4), toks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*")
    a = ap.parse_args()
    gold = load_gold()
    uids = sorted({u for u, _ in gold})
    models = a.models or sorted(p.name for p in RAW.iterdir() if p.is_dir()) if RAW.exists() else []
    empty = [m for m in models if not any((RAW / m).glob("r*.json"))]
    for m in empty:
        print(f"Skipped {m}: no outputs yet (see its run_log.csv)")
    models = [m for m in models if m not in empty]
    if not models:
        sys.exit("No model outputs in data/extracted/raw/ yet - run code/2_extraction/extract_llm.py first.")
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for model in models:
        for uid in uids:
            p = RAW / model / f"{uid}.json"
            data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
            parse_err = "_parse_error" in data or not data
            for sec, flds in (("metadata", METADATA), ("core", CORE), ("helpers", HELPERS)):
                for fld in flds:
                    g = gold.get((uid, fld))
                    if g is None:
                        continue
                    block = data.get(sec, {}) if isinstance(data, dict) else {}
                    m = block.get(fld) if isinstance(block, dict) else None
                    if fld in TEXT_FIELDS:
                        r = score_text(fld, g, m)
                    elif sec == "metadata":
                        r = score_meta(fld, g, m)
                    elif fld in ITEM_FIELDS:
                        r = score_items(fld, g, m)
                    else:
                        r = score_value(fld, g, m)
                    if parse_err and r["outcome"] != "unlabelled":
                        r["outcome"], r["error_type"] = "missed", "no_output_or_parse_error"
                    rows.append({"model": model, "utility_id": uid, "section": sec, "field": fld,
                                 "model_critical": fld in MODEL_CRITICAL, **r})
    cols = ["model", "utility_id", "section", "field", "model_critical", "outcome", "error_type",
            "gold_value", "gold_unit", "model_value", "model_unit", "prior_ok", "unit_ok",
            "gold_page", "model_page", "page_ok"]
    with open(OUT / "scores_long.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

    summ, md = [], ["# Extraction accuracy on the gold set", "",
                    "Generated by code/4_tests/score_extraction.py. 'Accuracy' = correct / scored fields "
                    "(unlabelled fields are not scored).", ""]
    md += ["| Model | Fields scored | Accuracy (all) | Model-critical scored | Accuracy (critical) "
           "| Missed | Invented | Wrong | Page ok | Unit ok | Cost USD (gold reports) |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    err_md = ["", "## Error types (wrong values)", "", "| Model | " + " | ".join(
        ["unit_x1000", "year_swap", "sign", "other_line", "item_count", "yn_flip", "meta_mismatch",
         "no_output_or_parse_error"]) + " |", "|---" * 9 + "|"]
    for model in models:
        R = [r for r in rows if r["model"] == model and r["outcome"] != "unlabelled"]
        C = [r for r in R if r["model_critical"]]
        oc = Counter(r["outcome"] for r in R)
        acc = lambda X: round(100 * sum(r["outcome"] == "correct" for r in X) / len(X), 1) if X else None
        share = lambda X, k: (round(100 * sum(r[k] is True for r in X) / max(1, sum(r[k] in (True, False) for r in X)), 1))
        cost, toks = cost_of(RAW / model)
        s = {"model": model, "n_scored": len(R), "acc_all_pct": acc(R), "n_critical": len(C),
             "acc_critical_pct": acc(C), "missed": oc["missed"], "invented": oc["invented"],
             "wrong": oc["wrong"], "page_ok_pct": share(R, "page_ok"), "unit_ok_pct": share(R, "unit_ok"),
             "cost_usd": cost, "tokens": toks}
        summ.append(s)
        md.append(f"| {model} | {s['n_scored']} | {s['acc_all_pct']}% | {s['n_critical']} | "
                  f"{s['acc_critical_pct']}% | {s['missed']} | {s['invented']} | {s['wrong']} | "
                  f"{s['page_ok_pct']}% | {s['unit_ok_pct']}% | {cost} |")
        et = Counter(r["error_type"] for r in R if r["error_type"])
        err_md.append(f"| {model} | " + " | ".join(str(et[k]) for k in
                      ["unit_x1000", "year_swap", "sign", "other_line", "item_count", "yn_flip",
                       "meta_mismatch", "no_output_or_parse_error"]) + " |")
    with open(OUT / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0])); w.writeheader(); w.writerows(summ)
    # per-field table: where do models fail?
    pf = ["", "## Accuracy per field (correct / scored, all models side by side)", "",
          "| Field | " + " | ".join(models) + " |", "|---" * (len(models) + 1) + "|"]
    for fld in METADATA + CORE + HELPERS:
        cells = []
        for model in models:
            X = [r for r in rows if r["model"] == model and r["field"] == fld and r["outcome"] != "unlabelled"]
            cells.append(f"{sum(r['outcome']=='correct' for r in X)}/{len(X)}" if X else "-")
        if any(c != "-" for c in cells):
            pf.append(f"| {fld}{' *' if fld in MODEL_CRITICAL else ''} | " + " | ".join(cells) + " |")
    pf.append(""); pf.append("\\* = used by the stress model.")
    (OUT / "summary.md").write_text("\n".join(md + err_md + pf) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nWritten: {OUT/'scores_long.csv'}, summary.csv, summary.md")


if __name__ == "__main__":
    main()
