"""Page finder: pick the pages of an annual report that can hold the figures we extract.

Step 3a of the pipeline (docs/product_workflow.md):
    find_pages.py -> (AI, prompts/extract_v2.txt) -> derive_fields.py -> check_inputs.py -> stress_model.py

The script searches the PDF text for the keywords in
config/page_keywords.json (taken from the "Search:" lines of docs/data_dictionary.md)
and keeps the best pages per report section. This makes the AI step cheaper and
easier to check: the AI only sees 15-30 pages instead of 60-150.

What it writes, for each utility (ID = start of the PDF file name, e.g. r02):
    data/pages/<id>_pages.txt    the selected pages, each starting with
                                 "=== PDF PAGE n ===", ready for the {PAGES}
                                 placeholder of prompts/extract_v2.txt
    data/pages/<id>.json         the same pages + which section group chose them
                                 and why (score, keywords hit)
and for the whole run:
    data/pages/find_pages_log.csv   one row per utility x group: pages chosen,
                                    best score, "no candidate page" flags
    data/pages/find_pages_run.json  date, script version, SHA-256 of every PDF
                                    and of the keyword file (reproducibility)
The extracted text of every PDF is cached in data/pages/_text/<id>.json, so a rerun
with changed keywords takes seconds. Delete the cache to re-read the PDFs.

Usage:
    python code/2_extraction/find_pages.py                      # all utilities in sample_final.csv
    python code/2_extraction/find_pages.py --only r02 r05       # some utilities
    python code/2_extraction/find_pages.py --pdf some.pdf --id test   # any single PDF

Requires: pdfplumber (falls back to pypdf if pdfplumber is missing).
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

VERSION = "1.1"
CONTINUATION_MIN_AMOUNTS = 15   # amounts on a page without heading that make it a table continuation
ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# Text handling
# ---------------------------------------------------------------------------
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "ae", "Ö": "oe",
                          "Ü": "ue", "ß": "ss", "­": "", " ": " "})
# German amounts as printed: 1.234.567,89 or 12.345 (thousands dots)
_AMOUNT = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?")


def normalise(text: str) -> str:
    """Lower case, umlauts as ae/oe/ue, join words split by a line-end hyphen,
    collapse whitespace. Only used for keyword matching, never for the output."""
    t = text.translate(_UMLAUTS).lower()
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)       # "Investitions-\nzuschuesse"
    return re.sub(r"\s+", " ", t)


def clean_for_output(text: str) -> str:
    """Keep the layout (columns matter for current vs prior year), but drop
    trailing spaces and runs of empty lines."""
    lines = [ln.rstrip() for ln in text.splitlines()]
    out, empty = [], 0
    for ln in lines:
        empty = empty + 1 if not ln else 0
        if empty <= 1:
            out.append(ln)
    return "\n".join(out).strip()


def extract_pages(pdf: Path) -> tuple[list[str], str]:
    """Return the text of every page (index 0 = PDF page 1) and the library used."""
    try:
        import pdfplumber
        with pdfplumber.open(pdf) as doc:
            texts = [(p.extract_text(layout=True) or "") for p in doc.pages]
        return [clean_for_output(t) for t in texts], f"pdfplumber {pdfplumber.__version__}"
    except ImportError:
        from pypdf import PdfReader
        import pypdf
        reader = PdfReader(str(pdf))
        texts = [(p.extract_text() or "") for p in reader.pages]
        return [clean_for_output(t) for t in texts], f"pypdf {pypdf.__version__}"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_text(pdf: Path, uid: str, cache_dir: Path) -> dict:
    """Read the PDF text, or take it from the cache if the PDF is unchanged."""
    cache = cache_dir / f"{uid}.json"
    digest = sha256(pdf)
    if cache.exists():
        data = json.loads(cache.read_text(encoding="utf-8"))
        if data.get("pdf_sha256") == digest:
            return data
    pages, lib = extract_pages(pdf)
    data = {"utility_id": uid, "report_file": str(pdf.relative_to(ROOT)) if pdf.is_relative_to(ROOT) else str(pdf),
            "pdf_sha256": digest, "extractor": lib, "pages": pages}
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def score_page(norm: str, group: dict) -> tuple[float, list[str]]:
    """Score = number of different keywords on the page, plus up to 2 points for
    tables full of amounts (statements are tables; prose pages also mention the
    words). 0 if the page misses min_hits or the require_any words."""
    hits = [kw for kw in group["keywords"] if kw in norm]
    if len(hits) < group.get("min_hits", 1):
        return 0.0, hits
    req = group.get("require_any")
    if req and not any(w in norm for w in req):
        return 0.0, hits
    score = float(len(hits))
    if group.get("table"):
        score += min(len(_AMOUNT.findall(norm)) / 20.0, 2.0)
    return score, hits


def select_pages(pages: list[str], cfg: dict) -> tuple[dict, dict]:
    """Return {pdf_page: {"groups": {...}}} for the kept pages and a per-group summary."""
    norms = [normalise(p) for p in pages]
    skip_words = cfg.get("skip_page_if_any", [])
    chosen, summary = {}, {}
    for gname, group in cfg["groups"].items():
        scored = []
        for i, norm in enumerate(norms):
            if any(w in norm for w in skip_words):
                continue
            s, hits = score_page(norm, group)
            if s > 0:
                scored.append((s, i + 1, hits))
        scored.sort(key=lambda x: (-x[0], x[1]))          # best score, then earlier page
        top = scored[: group.get("max_pages", 3)]
        picked = {p: {"score": round(s, 2), "hits": hits} for s, p, hits in top}
        if group.get("neighbours"):
            # Statements often run over two pages (Aktiva/Passiva, equity statement,
            # Anlagenspiegel). Keep the page before/after if it is a candidate for the
            # same group, and the page after if it is a table page without a heading.
            cand = {p: (s, hits) for s, p, hits in scored}
            for p in list(picked):
                for q in (p - 1, p + 1):
                    if q in picked or not 1 <= q <= len(norms):
                        continue
                    if q in cand:
                        picked[q] = {"score": round(cand[q][0], 2), "hits": cand[q][1], "neighbour_of": p}
                    elif q == p + 1 and not any(w in norms[q - 1] for w in skip_words) \
                            and len(_AMOUNT.findall(norms[q - 1])) >= CONTINUATION_MIN_AMOUNTS:
                        picked[q] = {"score": 0.0, "hits": [], "continuation_of": p}
        summary[gname] = {"pages": sorted(picked),
                          "best_score": round(top[0][0], 2) if top else 0.0,
                          "candidates": len(scored)}
        for p, info in picked.items():
            chosen.setdefault(p, {"groups": {}})["groups"][gname] = info
    return chosen, summary


# ---------------------------------------------------------------------------
# One utility
# ---------------------------------------------------------------------------
def run_one(uid: str, pdf: Path, cfg: dict, out_dir: Path) -> tuple[dict, list[dict]]:
    data = load_text(pdf, uid, out_dir / "_text")
    pages = data["pages"]
    n_empty = sum(1 for p in pages if len(p.strip()) < 30)
    scanned = n_empty > 0.5 * len(pages)
    chosen, summary = select_pages(pages, cfg) if not scanned else ({}, {})

    # Pages file for the prompt ({PAGES} placeholder)
    blocks = [f"=== PDF PAGE {p} ===\n{pages[p - 1]}" for p in sorted(chosen)]
    (out_dir / f"{uid}_pages.txt").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")

    detail = {
        "utility_id": uid, "report_file": data["report_file"], "pdf_sha256": data["pdf_sha256"],
        "extractor": data["extractor"], "n_pages_total": len(pages), "n_pages_empty": n_empty,
        "warning": "most pages have no text - probably a scanned PDF (not eligible)" if scanned else "",
        "n_pages_selected": len(chosen), "groups": summary,
        "pages": [{"page_pdf": p, **chosen[p], "text": pages[p - 1]} for p in sorted(chosen)],
    }
    (out_dir / f"{uid}.json").write_text(json.dumps(detail, ensure_ascii=False, indent=1), encoding="utf-8")

    rows = []
    for gname, group in cfg["groups"].items():
        s = summary.get(gname, {"pages": [], "best_score": 0.0, "candidates": 0})
        rows.append({"utility_id": uid, "group": gname, "pages": " ".join(map(str, s["pages"])),
                     "best_score": s["best_score"], "candidates": s["candidates"],
                     "flag": "" if s["pages"] else "no candidate page",
                     "fields": " ".join(group["fields"])})
    return detail, rows


def sample_targets(sample_csv: Path) -> list[tuple[str, Path]]:
    """Utilities in the sample: ID = start of the report file name (r02_JA_2025.pdf -> r02)."""
    targets = []
    with sample_csv.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("status", "sample") != "sample" or not row.get("report_file"):
                continue
            pdf = ROOT / row["report_file"]
            targets.append((pdf.stem.split("_")[0], pdf))
    return targets


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sample", default="data/sampling/sample_final.csv")
    ap.add_argument("--keywords", default="config/page_keywords.json")
    ap.add_argument("--out", default="data/pages")
    ap.add_argument("--only", nargs="*", help="utility IDs, e.g. r02 r05")
    ap.add_argument("--pdf", help="run on a single PDF instead of the sample")
    ap.add_argument("--id", help="utility ID for --pdf (default: start of the file name)")
    args = ap.parse_args()

    kw_path = ROOT / args.keywords
    cfg = json.loads(kw_path.read_text(encoding="utf-8"))
    out_dir = ROOT / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.pdf:
        pdf = Path(args.pdf).resolve()
        targets = [(args.id or pdf.stem.split("_")[0], pdf)]
    else:
        targets = sample_targets(ROOT / args.sample)
        if args.only:
            targets = [t for t in targets if t[0] in set(args.only)]
    if not targets:
        sys.exit("No utilities to process (check --only / --sample).")

    log_path = out_dir / "find_pages_log.csv"
    old_rows = []
    if log_path.exists() and (args.only or args.pdf):          # keep rows of utilities not rerun
        done = {t[0] for t in targets}
        with log_path.open(encoding="utf-8", newline="") as f:
            old_rows = [r for r in csv.DictReader(f) if r["utility_id"] not in done]

    all_rows, run_info = [], []
    for uid, pdf in targets:
        if not pdf.exists():
            print(f"{uid}: PDF missing ({pdf})")
            run_info.append({"utility_id": uid, "report_file": str(pdf), "error": "missing"})
            continue
        detail, rows = run_one(uid, pdf, cfg, out_dir)
        all_rows += rows
        empty = [r["group"] for r in rows if r["flag"]]
        print(f"{uid}: {detail['n_pages_selected']:>3} of {detail['n_pages_total']:>3} pages"
              + (f" | no page for: {', '.join(empty)}" if empty else "")
              + (f" | WARNING: {detail['warning']}" if detail["warning"] else ""))
        run_info.append({k: detail[k] for k in ("utility_id", "report_file", "pdf_sha256", "extractor",
                                                "n_pages_total", "n_pages_selected", "warning")})

    fields = ["utility_id", "group", "pages", "best_score", "candidates", "flag", "fields"]
    with log_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(sorted(old_rows + all_rows, key=lambda r: (r["utility_id"], list(cfg["groups"]).index(r["group"]))))

    (out_dir / "find_pages_run.json").write_text(json.dumps({
        "script": "code/2_extraction/find_pages.py", "version": VERSION,
        "run_at": dt.datetime.now().isoformat(timespec="seconds"),
        "keywords_file": args.keywords, "keywords_version": cfg.get("version"),
        "keywords_sha256": sha256(kw_path), "utilities": run_info,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Log: {log_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
