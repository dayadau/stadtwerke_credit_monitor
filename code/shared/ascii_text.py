"""Write German umlauts in ASCII form (project convention, see docs/decisions.md 2026-12-03).

Usage in other scripts:
    from ascii_text import to_ascii
    name = to_ascii("Stadtwerke Wülfrath")   # -> "Stadtwerke Wuelfrath"

Command line (converts files in place, links stay unchanged):
    python3 code/shared/ascii_text.py data/sampling/candidates_worksheet.csv docs/ai_log.md
"""
import csv
import re
import sys
from pathlib import Path

_MAP = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"})
_URL = re.compile(r"https?://\S+")
URL_COLUMNS = {"url", "source_url"}


def to_ascii(text: str) -> str:
    """Replace umlauts, but leave any http(s) link untouched."""
    out, last = [], 0
    for m in _URL.finditer(text):
        out.append(text[last:m.start()].translate(_MAP))
        out.append(m.group())
        last = m.end()
    out.append(text[last:].translate(_MAP))
    return "".join(out)


def convert_file(path: Path) -> None:
    if path.suffix.lower() == ".csv":
        rows = list(csv.reader(path.open(encoding="utf-8", newline="")))
        if not rows:
            return
        skip = {i for i, c in enumerate(rows[0]) if c in URL_COLUMNS}
        rows = [rows[0]] + [[c if i in skip else to_ascii(c) for i, c in enumerate(r)] for r in rows[1:]]
        with path.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)
    else:
        path.write_text(to_ascii(path.read_text(encoding="utf-8")), encoding="utf-8")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        convert_file(Path(p))
        print("converted", p)
