"""Turn your hand labels into the file the scorer reads.

    python3 code/4_tests/convert_gold.py

Reads   data/gold/gold_labels_selectively.csv   (your labelling file, ';'-separated,
                                                 written by Excel; never changed here)
Writes  data/gold/gold_labels.csv               (','-separated, read by score_extraction.py)

Only the frozen gold set (fields.GOLD_SET, decisions.md 6 Dec) is written.
Nothing is corrected or filled in: values, pages and labels are copied as you typed them.
The script only
  - maps your status words to the scorer's words:
        Found -> found,  Not found -> not_present,  Unsure / Not sure -> unclear (not scored)
  - keeps the prior-year unit in its own column (unit_prior) when it differs from the
    current-year unit (e.g. current year in EUR, Vorjahr in TEUR);
  - prints rows that look inconsistent, so you can fix them in YOUR file and run it again.
"""
import csv, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from fields import GOLD_SET, TEXT_FIELDS  # noqa: E402

SRC = ROOT / "data" / "gold" / "gold_labels_selectively.csv"
OUT = ROOT / "data" / "gold" / "gold_labels.csv"
COLS = ["utility_id", "utility_name", "section", "field", "status", "value_current",
        "value_prior", "unit", "unit_prior", "page_pdf", "page_printed", "label",
        "answer_yn", "note"]
STATUS = {"found": "found", "not found": "not_present", "not_found": "not_present",
          "not_present": "not_present", "unsure": "unclear", "not sure": "unclear",
          "unclear": "unclear", "": ""}


def main():
    with open(SRC, encoding="utf-8-sig", newline="") as f:
        sample = f.read(2048); f.seek(0)
        delim = ";" if sample.count(";") > sample.count(",") else ","
        rows = list(csv.DictReader(f, delimiter=delim))
    out, warn = [], []
    for r in rows:
        uid = r["utility_id"].strip()
        if uid not in GOLD_SET:
            continue
        g = lambda k: (r.get(k) or "").strip()
        raw_status = g("status").lower()
        if raw_status not in STATUS:
            warn.append(f"{uid} {g('field')}: unknown status '{g('status')}' -> treated as unclear")
        status = STATUS.get(raw_status, "unclear")
        unit_cur = g("unit_current") or g("unit")
        unit_pri = g("unit_prior")
        unit_prior_col = unit_pri if (unit_pri and unit_pri != unit_cur) else ""
        fld = g("field")
        # consistency hints (nothing is changed)
        if status == "not_present" and g("value_current") not in ("", "0"):
            warn.append(f"{uid} {fld}: status 'Not found' but a value is typed ('{g('value_current')}')")
        if status == "found" and not g("value_current") and fld not in TEXT_FIELDS:
            warn.append(f"{uid} {fld}: status 'Found' but no value")
        if status == "found" and g("value_current") and not unit_cur and fld not in TEXT_FIELDS:
            warn.append(f"{uid} {fld}: value without unit")
        if g("value_prior") and not (unit_pri or unit_cur):
            warn.append(f"{uid} {fld}: prior-year value without unit")
        if status == "found" and not g("page_pdf"):
            warn.append(f"{uid} {fld}: no page_pdf")
        if g("value_current") and not raw_status and fld not in TEXT_FIELDS and r["section"] != "metadata":
            warn.append(f"{uid} {fld}: value typed but no status -> set a status")
        out.append({"utility_id": uid, "utility_name": g("utility_name"), "section": g("section"),
                    "field": fld, "status": status, "value_current": g("value_current"),
                    "value_prior": g("value_prior"), "unit": unit_cur, "unit_prior": unit_prior_col,
                    "page_pdf": g("page_pdf"), "page_printed": g("page_printed"), "label": g("label"),
                    "answer_yn": g("answer_yn"), "note": g("note")})
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(out)
    n_lab = sum(1 for o in out if o["status"] in ("found", "not_present") or o["answer_yn"])
    print(f"Written {OUT.relative_to(ROOT)}: {len(out)} rows for {sorted(GOLD_SET)}, "
          f"{n_lab} labelled, {sum(o['status']=='unclear' for o in out)} unclear (not scored).")
    if warn:
        print("\nCheck these rows in your labelling file (nothing was changed):")
        for x in warn:
            print("  -", x)


if __name__ == "__main__":
    main()
