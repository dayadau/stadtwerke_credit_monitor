"""
Stadtwerke Credit Monitor - build dashboard_v3.html (one file, works offline).

Reads   results/model/rXX.json            scenario results (run_model.py)
        data/clean/inputs/rXX.csv         report figures with page, label and status (derive_fields.py)
        data/sampling/random_order_full.csv, sample_final.csv   names and states (utility_names.py)
        docs/dashboard_interpretation.md  optional: lines starting with "- " appear as "What the results mean"
        code/5_dashboard/dashboard_template_v3.html   layout, charts and the "where does this number come from" texts
                                          (v3 = after the independent AI review, docs/dashboard_review.md)
        results/dashboard_extras.json     extra numbers for v3 (dashboard_extras.py)
        results/backtest/, results/extraction/summary.csv   accuracy figures for v3
        downloads/                        files for the Download menu (build_downloads.py); only used by the new design
Writes  dashboard_v3.html (v1 and v2 with their templates are kept in archive/dashboard_versions/)

Run:    python3 code/5_dashboard/build_dashboard.py     (after run_model.py and dashboard_extras.py), then open dashboard_v3.html
The model is not run here and no result is changed. Python standard library only. No AI in this file.
"""
import base64
import csv
import gzip
import json
from pathlib import Path
import sys

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from ascii_text import to_ascii
from utility_names import utilities

ROOT = Path(__file__).resolve().parents[2]
MARK = "SHOW IN DASHBOARD:"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def slim(scenario):
    """Keep what the page shows; full precision, so that the page can be checked against the result files."""
    s = scenario["summary"]
    return {"name": scenario["scenario"], "set": scenario["settings"], "b25": s["breach_25"], "b20": s["breach_20"],
            "path": [{k: v for k, v in p.items() if k not in ("identity_err", "t")} for p in scenario["path"]]}


def downloads():
    """Files for the Download menu, packed into the page so that it stays one file and works offline."""
    d, b64 = ROOT / "downloads", lambda b: base64.b64encode(b).decode("ascii")
    if not (d / "files.json").exists():
        return {"csv": []}
    out = {"csv": [[n, t, b64(gzip.compress((d / "csv" / n).read_bytes(), mtime=0))] for n, t in json.loads((d / "files.json").read_text(encoding="utf-8"))]}
    for key, name in (("zip", "stadtwerke_data_csv.zip"), ("xlsx", "stadtwerke_credit_monitor.xlsx")):
        if (d / name).exists():
            out[key] = b64((d / name).read_bytes())
    return out


def accuracy():
    """Backtest and AI reading accuracy for the tab "How sure is this?" in v3."""
    bt = {(r["set"], r["group"]): r for r in rows(ROOT / "results/backtest/by_group.csv")}
    ai = next(r for r in rows(ROOT / "results/extraction/summary.csv") if r["model"] == "anthropic_claude-haiku-5.5")
    miss, n = "mean_abs_error_pp", int(ai["n_scored"])
    return {"bt3": float(bt["official", "all"][miss]), "n11": int(bt["extended", "all"]["n"]),
            "medium": float(bt["extended", "medium_sized_stadtwerk"][miss]), "small": float(bt["extended", "small_classic"][miss]),
            "n": n, "ok": n - int(ai["missed"]) - int(ai["invented"]) - int(ai["wrong"])}


def main():
    extras = json.loads((ROOT / "results/dashboard_extras.json").read_text(encoding="utf-8"))
    sample = utilities()
    out = []
    for f in sorted((ROOT / "results/model").glob("r[0-9][0-9].json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        uid, s = d["utility_id"], sample[d["utility_id"]]
        inputs = []
        for r in rows(ROOT / "data/clean/inputs" / f"{uid}.csv"):
            if r["status"] == "meta" or r["field"].startswith("h_"):
                continue
            note = r["flags"].split(MARK, 1)[1].strip() if MARK in r["flags"] else ""
            inputs.append({"f": r["field"], "v": r["value"], "u": r["unit"], "st": r["status"], "rule": r["rule"],
                           "pdf": r["page_pdf"], "pg": r["page_printed"], "lab": r["label"], "note": r["note"],
                           "flag": r["flags"], "show": note.split(" (checked by hand", 1)[0]})
        pc = d["plan_profit_case"]
        out.append({
            "id": uid, "short": s["short"], "name": s["name"], "state": s["state"], "cluster": d["cluster"],
            "accounts": "group accounts" if s["accounts_level"] == "Konzern" else "single company",
            "pdf": s["report_file"], "base": d["base"], "status": d["input_status"], "notes": d["notes"],
            "flags": d["base_year_flags"], "inputs": inputs, "sc": [slim(x) for x in d["scenarios"]],
            "plan": {"year": pc["plan_year"], "profit": pc["plan_profit"], "pg": pc["page_printed"],
                     "sc": [slim(x) for x in pc["scenarios"]]} if pc else None,
            "options": d["options"], "solve": d["solve_for"], "tornado": d["tornado"], "backtest": d["backtest"],
            "x": extras[uid]})
    log = json.loads((ROOT / "results/model/run_log.json").read_text(encoding="utf-8"))
    text = ROOT / "docs/dashboard_interpretation.md"
    bullets = [x[2:].strip() for x in text.read_text(encoding="utf-8").splitlines() if x.startswith("- ")] if text.exists() else []
    data = {"run_at": log["run_at"], "version": log["model_version"], "assumptions": log["assumptions"],
            "bullets": bullets, "sure": accuracy(), "u": out}
    payload = to_ascii(json.dumps(data, ensure_ascii=False)).replace("</", "<\\/")
    files = json.dumps(downloads())
    template = Path(__file__).resolve().parent / "dashboard_template_v3.html"
    html = template.read_text(encoding="utf-8").replace("__DATA__", payload).replace("__FILES__", files)
    (ROOT / "dashboard_v3.html").write_text(html, encoding="utf-8")
    print(f"dashboard_v3.html written: {len(out)} utilities, model run {log['run_at']}, {len(bullets)} interpretation bullets")


if __name__ == "__main__":
    main()
