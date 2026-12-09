"""Compare the Excel hand check of Neubrandenburg with the code, line by line.

    python3 code/4_tests/compare_handcheck.py

Reads   results/handcheck_r05.xlsx   (save it in Excel first)
        results/model/r05.json       (scenario "2x, status quo")
Changes nothing. "ok" = difference below 1 euro. No extra package needed.
"""
import argparse
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
ROWS = {37: "Capex", 38: "G", 39: "Dep", 40: "Rel", 41: "Base", 42: "EBITDA", 43: "PBI", 44: "Int", 45: "NP",
        46: "Tr", 47: "IF", 48: "Gap", 49: "D", 50: "E", 51: "S", 52: "A", 56: "ratio"}
TOLERANCE = 1e-6      # EUR m = 1 euro


def read_cells(path):
    """Calculated numbers of the first sheet, e.g. {"E37": 65.098}."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    cells = {}
    for c in root.iter(NS + "c"):
        v = c.find(NS + "v")
        if v is not None and c.get("t", "n") == "n" and re.fullmatch(r"[A-Z]+\d+", c.get("r", "")):
            cells[c.get("r")] = float(v.text)
    return cells


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--excel", default=str(ROOT / "results" / "handcheck_r05.xlsx"))
    x = read_cells(ap.parse_args().excel)
    result = json.loads((ROOT / "results" / "model" / "r05.json").read_text(encoding="utf-8"))
    path = next(s["path"] for s in result["scenarios"] if s["scenario"] == "2x, status quo")
    bad = 0
    print(f"{'Year':6}{'Line':9}{'Excel':>13}{'Code':>13}{'Difference':>13}")
    for col, year in zip("EFG", path):
        for row, key in ROWS.items():
            mine, code = x.get(f"{col}{row}"), year[key]
            ok = mine is not None and abs(mine - code) < TOLERANCE
            bad += not ok
            left = f"{mine:13.4f}" if mine is not None else f"{'empty':>13}"
            diff = f"{mine - code:13.4f}" if mine is not None else f"{'-':>13}"
            print(f"{year['year']:<6}{key:9}{left}{code:13.4f}{diff}  {'ok' if ok else '<-- CHECK ' + col + str(row)}")
        check = x.get(f"{col}57")
        ok = check is not None and abs(check) < TOLERANCE
        bad += not ok
        print(f"{year['year']:<6}balance check in Excel: {'0, ok' if ok else f'{check} <-- CHECK {col}57'}\n")
    total = len(path[:3]) * (len(ROWS) + 1)
    print(f"{total - bad} of {total} ok. " + ("Excel = code for 3 years." if not bad else "Look at the first CHECK line; later ones often follow from it."))


if __name__ == "__main__":
    main()
