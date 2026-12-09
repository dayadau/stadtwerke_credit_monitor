#!/usr/bin/env python3
"""
Reproducible sample selection for the Stadtwerke Credit Monitor.

Two steps:

  1) draw    Build the sampling frame from the Marktstammdatenregister (MaStR)
             export(s) of grid operators, remove duplicates and clearly
             non-municipal operators (keyword list), then put the WHOLE frame
             in a random order with a fixed seed. The first N names are the
             candidate list (worksheet) you screen by hand.

  2) select  After you have filled in the worksheet (owner, report online,
             total assets, equity ratio, ...), the script sorts every screened
             candidate into Agora's clusters with fixed thresholds and walks
             down the random order, filling the quota per cluster. Everything
             is decided by written rules, not by hand.

Only the Python standard library is used, so the result does not depend on
package versions. Same input files + same rules file  ->  same output.

Usage:
  python code/1_sampling/sample_stadtwerke.py draw     (reads all CSVs in data/raw/mastr/)
  python code/1_sampling/sample_stadtwerke.py select
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import platform
import random
import re
import sys
from pathlib import Path

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from current_files import current

SCRIPT_VERSION = "1.1"  # 1.1: rows with exclude_reason are excluded
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RULES = ROOT / "config" / "sampling_rules.json"
DEFAULT_EXCLUDE = ROOT / "config" / "exclude_keywords.txt"
DEFAULT_OUT = ROOT / "data" / "sampling"

# Columns you fill in by hand during screening (empty after the draw).
SCREENING_COLS = [
    "parent_company",          # company whose accounts you use (parent level, like Agora)
    "majority_public_owner",   # y/n  (city / municipalities own > 50%)
    "hgb",                     # y/n  (accounts under German GAAP, not IFRS)
    "report_online",           # y/n  (Jahresabschluss + Lagebericht freely available)
    "text_pdf",                # y/n  (text can be selected; not a scan)
    "fiscal_year",
    "total_assets_eur_m",      # Bilanzsumme in million EUR
    "equity_ratio_pct",        # Eigenkapital / Bilanzsumme in%
    "municipalities_served",   # only needed for 50-500 m EUR utilities
    "source_url",
    "note",
]

LEGAL_FORMS = r"\b(gmbh|mbh|co|kg|kgaa|ag|se|eg|aör|aoer|ohg|gbr|ug|haftungsbeschränkt|und|&)\b"


# ----------------------------------------------------------------- helpers
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_table(path: Path) -> list[dict]:
    """Read a CSV export whatever its encoding or delimiter (MaStR uses ';')."""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    sample = text[:5000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
        delim = dialect.delimiter
    except csv.Error:
        delim = ";" if sample.count(";") > sample.count(",") else ","
    return list(csv.DictReader(text.splitlines(), delimiter=delim))


def find_col(headers: list[str], wanted: str | None, patterns: list[str]) -> str | None:
    if wanted:
        if wanted not in headers:
            sys.exit(f"Column '{wanted}' not found. Available: {headers}")
        return wanted
    for p in patterns:
        for h in headers:
            if re.search(p, h, flags=re.I):
                return h
    return None


def norm_name(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^\wäöüß&]+", " ", s)
    s = re.sub(LEGAL_FORMS, " ", s)
    return re.sub(r"\s+", " ", s).strip()


def to_float(x: str | None) -> float | None:
    if x is None:
        return None
    x = x.strip().replace("%", "").replace(" ", "")
    if not x:
        return None
    if "," in x and "." in x:          # 1.234,5  -> 1234.5
        x = x.replace(".", "").replace(",", ".")
    else:
        x = x.replace(",", ".")
    try:
        return float(x)
    except ValueError:
        return None


def yes(x: str | None) -> bool:
    return (x or "").strip().lower() in {"y", "yes", "j", "ja", "1", "true"}


def write_csv(path: Path, rows: list[dict], cols: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# -------------------------------------------------------------------- draw
def cmd_draw(a: argparse.Namespace) -> None:
    rules = json.loads(Path(a.rules).read_text(encoding="utf-8"))
    seed = a.seed if a.seed is not None else rules["seed"]
    n = a.n if a.n is not None else rules["n_candidates"]
    keywords = [
        k.strip() for k in Path(a.exclude).read_text(encoding="utf-8").splitlines()
        if k.strip() and not k.strip().startswith("#")
    ]
    out = Path(a.out)

    # default input: every CSV in data/raw/mastr/ (power list first, so its rows win duplicates)
    if not a.input:
        mastr_dir = ROOT / "data" / "raw" / "mastr"
        a.input = sorted(mastr_dir.glob("*.csv"), key=lambda q: ("strom" not in q.name.lower(), q.name))
        if not a.input:
            sys.exit(f"No CSV files found in {mastr_dir}.\n"
                     "Download the MaStR lists first (see docs/sampling_method.md, section 1) "
                     "and save them there, or pass them with --input.")
        print("Input files:", ", ".join(q.name for q in a.input))

    log = {
        "step": "draw",
        "script_version": SCRIPT_VERSION,
        "script_sha256": sha256(Path(__file__)),
        "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "seed": seed,
        "n_candidates": n,
        "rules_file": {"path": str(a.rules), "sha256": sha256(Path(a.rules))},
        "exclude_file": {"path": str(a.exclude), "sha256": sha256(Path(a.exclude)),
                         "keywords": keywords},
        "inputs": [],
    }

    # 1. read and stack all exports (e.g. power + gas grid operators)
    rows = []
    for file_idx, p in enumerate(map(Path, a.input)):
        t = read_table(p)
        headers = list(t[0].keys()) if t else []
        name_c = find_col(headers, a.name_col, [r"^name", r"name des marktakteurs", r"name"])
        id_c = find_col(headers, a.id_col, [r"mastr.*nr", r"mastr", r"nummer"])
        state_c = find_col(headers, a.state_col, [r"bundesland"])
        if not name_c:
            sys.exit(f"No name column found in {p}. Use --name-col. Headers: {headers}")
        log["inputs"].append({"path": str(p), "sha256": sha256(p), "rows": len(t),
                              "name_col": name_c, "id_col": id_c, "state_col": state_c})
        for r in t:
            name = (r.get(name_c) or "").strip()
            if not name:
                continue
            rows.append({
                "mastr_id": (r.get(id_c) or "").strip() if id_c else "",
                "name": name,
                "state": (r.get(state_c) or "").strip() if state_c else "",
                "source_file": p.name,
                "_file_idx": file_idx,
            })
    log["rows_with_name"] = len(rows)

    # 2. stable order BEFORE shuffling, so the row order of the export cannot
    #    change the result (only the content of the export matters).
    #    For duplicates, the entry from the first --input file is kept.
    rows.sort(key=lambda r: (norm_name(r["name"]), r["_file_idx"], r["mastr_id"]))

    # 3. remove duplicates (same operator in power and gas list, spelling variants)
    seen, frame, dups = {}, [], []
    for r in rows:
        k = norm_name(r["name"])
        if k in seen:
            dups.append({**r, "duplicate_of": seen[k]})
        else:
            seen[k] = r["name"]
            frame.append(r)
    log["duplicates_removed"] = len(dups)

    # 4. exclusion keywords, fixed before the draw
    kept, excluded = [], []
    for r in frame:
        hit = next((k for k in keywords if k.lower() in r["name"].lower()), None)
        if hit:
            excluded.append({**r, "excluded_keyword": hit})
        else:
            kept.append(r)
    log["excluded_by_keyword"] = len(excluded)
    log["frame_size"] = len(kept)

    # 5. random order of the WHOLE frame with a fixed seed
    rng = random.Random(seed)
    order = kept[:]
    rng.shuffle(order)
    for i, r in enumerate(order, start=1):
        r["rank"] = i
        for c in SCREENING_COLS:
            r[c] = ""

    base = ["rank", "mastr_id", "name", "state", "source_file"]
    write_csv(out / "frame_duplicates.csv", dups, ["mastr_id", "name", "state", "source_file", "duplicate_of"])
    write_csv(out / "frame_excluded.csv", excluded, ["mastr_id", "name", "state", "source_file", "excluded_keyword"])
    write_csv(out / "random_order_full.csv", order, base)
    write_csv(out / "candidates_worksheet_new_draw.csv", order[:n], base + SCREENING_COLS)
    log["outputs"] = {
        "random_order_full.csv": len(order),
        "candidates_worksheet_new_draw.csv": min(n, len(order)),
        "frame_duplicates.csv": len(dups),
        "frame_excluded.csv": len(excluded),
    }
    (out / "draw_log.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Frame: {log['rows_with_name']} names -> {len(dups)} duplicates, "
          f"{len(excluded)} excluded -> {len(kept)} in frame")
    print(f"Seed {seed}: wrote top {min(n, len(order))} to {out/'candidates_worksheet_new_draw.csv'}")
    print(f"Full random order: {out/'random_order_full.csv'}   Log: {out/'draw_log.json'}")


# ------------------------------------------------------------------ select
def classify(r: dict, t: dict) -> tuple[str | None, str]:
    """Agora cluster from total assets, owner, municipalities served, equity ratio."""
    ta = to_float(r.get("total_assets_eur_m"))
    if ta is None:
        return None, "missing total_assets_eur_m"
    if ta > t["total_assets_large_above_eur_m"]:
        return ("public_energy_group" if yes(r.get("majority_public_owner"))
                else "private_energy_group"), ""
    if ta >= t["total_assets_small_below_eur_m"]:
        m = to_float(r.get("municipalities_served"))
        if m is None:
            return None, "missing municipalities_served (needed for 50-500 m EUR)"
        return ("medium_regional_operator" if m >= t["supra_regional_from_municipalities"]
                else "medium_sized_stadtwerk"), ""
    eq = to_float(r.get("equity_ratio_pct"))
    if eq is None:
        return None, "missing equity_ratio_pct (needed below 50 m EUR)"
    if eq < t["equity_ratio_low_below_pct"]:
        return "small_highly_indebted", ""
    if eq > t["equity_ratio_high_above_pct"]:
        return "small_wealthy", ""
    return "small_classic", ""


def cmd_select(a: argparse.Namespace) -> None:
    rules = json.loads(Path(a.rules).read_text(encoding="utf-8"))
    t, quotas, n_res = rules["thresholds"], rules["quotas"], rules["reserves_per_cluster"]
    ws_path = Path(a.worksheet) if a.worksheet else ROOT / current("worksheet")
    print(f"Worksheet used: {ws_path}")
    rows = sorted(read_table(ws_path), key=lambda r: int(r["rank"]))
    out = Path(a.out)

    accepted = {c: 0 for c in quotas}
    reserves = {c: 0 for c in quotas}
    parents_used: dict[str, int] = {}
    last_screened = 0

    for r in rows:
        screened = any((r.get(c) or "").strip() for c in SCREENING_COLS if c != "note")
        if not screened:
            r["status"], r["cluster"], r["reason"] = "not_screened", "", ""
            continue
        last_screened = int(r["rank"])

        # eligibility rules (all must hold)
        fails = [c for c in ("majority_public_owner", "hgb", "report_online", "text_pdf")
                 if not yes(r.get(c))]
        if fails:
            r["status"], r["cluster"], r["reason"] = "ineligible", "", "no: " + ", ".join(fails)
            continue
        # v1.1 (4 Dec 2026): hand exclusions, e.g. Eigenbetrieb (decisions.md, 4 Dec)
        if (r.get("exclude_reason") or "").strip():
            r["status"], r["cluster"], r["reason"] = "excluded", "", r["exclude_reason"].strip()
            continue

        parent = norm_name(r.get("parent_company") or r["name"])
        if parent in parents_used:
            r["status"], r["cluster"] = "duplicate_parent", ""
            r["reason"] = f"same parent as rank {parents_used[parent]}"
            continue

        cluster, why = classify(r, t)
        r["cluster"] = cluster or ""
        if cluster is None:
            r["status"], r["reason"] = "incomplete", why
            continue
        parents_used[parent] = int(r["rank"])

        if accepted[cluster] < quotas.get(cluster, 0):
            accepted[cluster] += 1
            r["status"], r["reason"] = "sample", f"{cluster} #{accepted[cluster]}"
        elif quotas.get(cluster, 0) > 0 and reserves[cluster] < n_res:
            reserves[cluster] += 1
            r["status"], r["reason"] = "reserve", f"{cluster} reserve #{reserves[cluster]}"
        else:
            r["status"], r["reason"] = "quota_full", f"{cluster} already full"

    cols = list(rows[0].keys()) if rows else []
    for c in ("status", "cluster", "reason"):
        if c not in cols:
            cols.append(c)
    write_csv(out / "selection_result.csv", rows, cols)
    write_csv(out / "sample_final.csv", [r for r in rows if r["status"] == "sample"], cols)

    shortfall = {c: quotas[c] - accepted[c] for c in quotas if accepted[c] < quotas[c]}
    status_counts: dict[str, int] = {}
    for r in rows:
        status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1
    log = {
        "step": "select",
        "script_version": SCRIPT_VERSION,
        "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "worksheet": {"path": str(ws_path), "sha256": sha256(ws_path)},
        "rules_file": {"path": str(a.rules), "sha256": sha256(Path(a.rules))},
        "thresholds": t, "quotas": quotas,
        "accepted": accepted, "reserves": reserves, "shortfall": shortfall,
        "status_counts": status_counts,
        "screened_down_to_rank": last_screened,
    }
    (out / "selection_log.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")

    print("Cluster                     sample / quota   reserves")
    for c in quotas:
        if quotas[c]:
            print(f"  {c:<26}{accepted[c]:>3} / {quotas[c]:<8}{reserves[c]:>5}")
    print(f"Status counts: {status_counts}")
    if shortfall:
        print(f"\nShortfall {shortfall}. Rule: continue screening in random_order_full.csv "
              f"from rank {last_screened + 1}, copy those rows into the worksheet, run select again.")
    print(f"\nWrote {out/'sample_final.csv'}, {out/'selection_result.csv'}, {out/'selection_log.json'}")


# -------------------------------------------------------------------- main
def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("draw", help="build frame and random order")
    d.add_argument("--input", nargs="*", help="MaStR export CSV(s); default: all CSVs in data/raw/mastr/")
    d.add_argument("--rules", default=str(DEFAULT_RULES))
    d.add_argument("--exclude", default=str(DEFAULT_EXCLUDE))
    d.add_argument("--out", default=str(DEFAULT_OUT))
    d.add_argument("--seed", type=int, help="overrides seed in rules file (avoid!)")
    d.add_argument("--n", type=int, help="overrides n_candidates in rules file")
    d.add_argument("--name-col"); d.add_argument("--id-col"); d.add_argument("--state-col")
    d.set_defaults(func=cmd_draw)

    s = sub.add_parser("select", help="classify screened candidates and fill quotas")
    s.add_argument("--worksheet", help="default: worksheet in config/current_files.json")
    s.add_argument("--rules", default=str(DEFAULT_RULES))
    s.add_argument("--out", default=str(DEFAULT_OUT))
    s.set_defaults(func=cmd_select)

    if len(sys.argv) == 1:
        print("Tell the script which step to run, for example:\n\n"
              "  python3 code/1_sampling/sample_stadtwerke.py draw     # step 1: random order + candidate worksheet\n"
              "  python3 code/1_sampling/sample_stadtwerke.py select   # step 2: after you filled in the worksheet\n\n"
              "More options: python3 code/1_sampling/sample_stadtwerke.py draw -h")
        sys.exit(1)
    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
