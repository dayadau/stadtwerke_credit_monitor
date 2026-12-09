"""Compare your hand check of 2 utilities outside the gold set with the AI values (decision D5).

    python3 code/4_tests/score_handcheck.py

Reads   data/gold/handcheck_labels.csv                 your values (';'-separated, opens in Excel)
        data/extracted/raw/<model>/rXX.json            AI output (default: Haiku 5.5)
Writes  results/extraction/handcheck_outside_gold.csv  one row per field: your value, AI value, result

Label from the PDF BEFORE you run this: it prints the AI values. A utility is only compared
once all of its rows have a status. Same comparison rules as score_extraction.py.
Status words: Found / Not found / Unsure. Text fields (quote): y or n in answer_yn.
"""
import argparse, csv, json, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from convert_gold import STATUS  # noqa: E402
from current_files import current  # noqa: E402
from fields import CORE, TEXT_FIELDS  # noqa: E402
from score_extraction import score_text, score_value  # noqa: E402

LABELS = ROOT / "data" / "gold" / "handcheck_labels.csv"
OUT = ROOT / "results" / "extraction" / "handcheck_outside_gold.csv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", help="default: ai_outputs in config/current_files.json")
    model = ap.parse_args().model or Path(current("ai_outputs")).name
    print(f"AI outputs used: {model}")
    with open(LABELS, encoding="utf-8-sig", newline="") as f:
        head = f.readline(); f.seek(0)
        rows = list(csv.DictReader(f, delimiter=";" if head.count(";") > head.count(",") else ","))
    by_uid = defaultdict(list)
    for r in rows:
        by_uid[r["utility_id"].strip()].append({k: (v or "").strip() for k, v in r.items() if k})
    out = []
    for uid, rs in by_uid.items():
        blank = [r["field"] for r in rs if not (r["status"] or r["answer_yn"])]
        if blank:
            print(f"{uid}: not compared yet, no status for: {', '.join(blank)}")
            continue
        data = json.loads((ROOT / "data/extracted/raw" / model / f"{uid}.json").read_text(encoding="utf-8"))
        for r in rs:
            fld = r["field"]
            ai = data.get("core" if fld in CORE else "helpers", {}).get(fld)
            g = {**r, "status": STATUS.get(r["status"].lower(), "unclear"), "unit": r["unit_current"]}
            if fld in TEXT_FIELDS:
                s = score_text(fld, g, ai)
            else:
                s = score_value(fld, g, ai)
            out.append({"utility_id": uid, "field": fld, "outcome": s["outcome"], "error_type": s["error_type"],
                        "my_value": s["gold_value"], "my_unit": r["unit_current"], "ai_value": s["model_value"],
                        "ai_unit": (ai or {}).get("unit", ""), "prior_ok": s.get("prior_ok", ""),
                        "my_page": r["page_pdf"], "ai_page": (ai or {}).get("page_pdf", "")})
    if not out:
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    for o in out:
        print(f"{o['utility_id']} {o['field']:24s} {o['outcome']:10s} mine {o['my_value']} {o['my_unit']} (p. {o['my_page']})"
              f" | AI {o['ai_value']} {o['ai_unit']} (p. {o['ai_page']})")
    n = Counter(o["outcome"] for o in out if o["outcome"] != "unlabelled")
    print(f"Correct: {n['correct']} of {sum(n.values())} scored fields. Written: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
