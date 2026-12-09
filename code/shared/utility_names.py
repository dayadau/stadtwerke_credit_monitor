"""Names of the Stadtwerke. Nothing is typed by hand here.

ID      rank in the random draw: rank 2 -> r02
Source  data/sampling/random_order_full.csv   name and state (official MaStR register entry)
        data/sampling/sample_final.csv        parent company, only if the GROUP accounts are used. The random
                                              order names the grid operator, e.g. "SWE Netz GmbH (Ettlingen)",
                                              but the figures come from its parent, Stadtwerke Ettlingen GmbH
The short name is cut from the company name by short_name(). Umlauts are written as ae, oe, ue (ascii_text.py).
"""
import csv
from pathlib import Path

from ascii_text import to_ascii

SAMPLING = Path(__file__).resolve().parents[2] / "data" / "sampling"


def short_name(company):
    """'Stadtwerke Lehrte GmbH' -> 'Lehrte', 'Neubrandenburger Stadtwerke GmbH' -> 'Neubrandenburg'"""
    words = company.split()
    if words[0].endswith("stadtwerke"):                 # Halberstadtwerke -> Halberstadt
        return words[0][:-len("werke")]
    if words[0].endswith("er"):                         # Neubrandenburger ... -> Neubrandenburg
        return words[0][:-len("er")]
    return " ".join(w for w in words if w not in ("Stadtwerke", "Zweckverband", "GmbH", "mbH"))


def utilities():
    """{'r02': {'name': company whose accounts are used, 'short': ..., 'state': ..., plus the columns of sample_final.csv}}"""
    def read(name):
        with (SAMPLING / name).open(encoding="utf-8-sig", newline="") as f:
            return {int(r["rank"]): r for r in csv.DictReader(f)}
    draw, out = read("random_order_full.csv"), {}
    for rank, s in read("sample_final.csv").items():
        d = draw[rank]
        if d["mastr_id"] != s["mastr_id"]:
            raise SystemExit(f"rank {rank}: random_order_full.csv and sample_final.csv name different companies")
        name = s["parent_company"].replace(" (Konzern)", "") if s["accounts_level"] == "Konzern" else d["name"]
        name = to_ascii(name)
        out[f"r{rank:02d}"] = {**s, "name": name, "short": short_name(name), "state": to_ascii(d["state"])}
    return out


if __name__ == "__main__":
    for uid, u in utilities().items():
        print(f"{uid}  {u['short']:<22}{u['name']}, {u['state']}")
