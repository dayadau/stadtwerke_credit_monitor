"""Show the extraction scores as a table in the browser.

    python3 code/4_tests/score_extraction.py      # scores first, if there are new AI outputs
    python3 code/4_tests/show_scores.py           # writes results/extraction/scores.html and opens it

Reads   results/extraction/scores_long.csv, data/extracted/raw/<model>/ (prompt version, cost)
"""
import csv
import json
import webbrowser
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "extracted" / "raw"
SRC = ROOT / "results" / "extraction" / "scores_long.csv"
OUT = ROOT / "results" / "extraction" / "scores.html"
CSS = """body{font:15px/1.5 Arial,sans-serif;color:#1f2933;max-width:1050px;margin:40px auto;padding:0 20px}
h1{font-size:24px;margin:0}h2{font-size:17px;margin:32px 0 8px}p{color:#52606d;margin:4px 0}
.w{overflow-x:auto}table{border-collapse:collapse;width:100%}th{background:#1f3864;color:#fff;font-weight:600}
th,td{padding:9px 12px;text-align:right;border-bottom:1px solid #d9e2ec}th.l,td.l{text-align:left}
td small{display:block;color:#52606d}.low{background:#fde8e8;font-weight:600}"""


def share(rows, good):
    n, k = len(rows), sum(good(r) for r in rows)
    return (100 * k / n, f"{k} of {n}") if n else (None, "")


def table(head, rows, left):
    cls = lambda i: ' class="l"' if i < left else ""
    h = "".join(f"<th{cls(i)}>{escape(x)}</th>" for i, x in enumerate(head))
    b = "".join("<tr>" + "".join(c if c.startswith("<td") else f"<td{cls(i)}>{escape(c)}</td>"
                                 for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<div class="w"><table><tr>{h}</tr>{b}</table></div>'


def pct(x):
    if x[0] is None:
        return "<td>-</td>"
    return f'<td{" class=low" if x[0] < 90 else ""}>{x[0]:.1f}%<small>{x[1]}</small></td>'


def main():
    with SRC.open(encoding="utf-8", newline="") as f:
        data = list(csv.DictReader(f))
    uids = sorted({r["utility_id"] for r in data})
    summary, wrong = [], []
    for m in sorted({r["model"] for r in data}):
        rows = [r for r in data if r["model"] == m]
        scored = [r for r in rows if r["outcome"] != "unlabelled"]
        ok = lambda r: r["outcome"] == "correct"
        version = json.loads((RAW / m / f"{uids[0]}.json").read_text(encoding="utf-8")).get("prompt_version", "?")
        with (RAW / m / "run_log.csv").open(encoding="utf-8", newline="") as f:
            cost = {r["utility_id"]: float(r["cost_usd"]) for r in csv.DictReader(f)
                    if r["utility_id"] in uids and r["status"] == "ok"}
        name = m.split("__")[0].replace("anthropic_claude-", "").replace("-", " ").capitalize()
        summary.append([name, version, pct(share(scored, ok)),
                        pct(share([r for r in scored if r["model_critical"] == "True"], ok)),
                        pct(share([r for r in scored if r["prior_ok"]], lambda r: r["prior_ok"] == "True")),
                        pct(share([r for r in scored if r["page_ok"]], lambda r: r["page_ok"] == "True")),
                        f"{sum(cost.values()):.2f}"])
        wrong += [[name, version, r["utility_id"], r["field"], r["gold_value"] or "(empty)",
                   r["model_value"] or "(empty)"] for r in scored if not ok(r)]
    html = (f"<!DOCTYPE html><html lang=en><meta charset=utf-8><title>Extraction scores</title><style>{CSS}</style>"
            f"<h1>Extraction scores</h1><p>AI answers compared with the hand labels of {len(uids)} gold reports "
            f"({', '.join(uids)}). Red = below 90%.</p><h2>Models and prompts</h2>"
            + table(["Model", "Prompt", "All fields", "Model-critical fields", "Prior-year value", "Correct page",
                     "Cost (USD)"], summary, 2)
            + "<p>All fields counts the current-year value only. The prior-year value is scored separately.</p>"
            + "<h2>Fields counted as wrong</h2>"
            + table(["Model", "Prompt", "Report", "Field", "Hand label", "AI answer"], wrong, 4) + "</html>")
    OUT.write_text(html, encoding="utf-8")
    print(f"Written: {OUT.relative_to(ROOT)}")
    webbrowser.open(OUT.as_uri())


if __name__ == "__main__":
    main()
