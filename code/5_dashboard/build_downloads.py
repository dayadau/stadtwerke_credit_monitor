"""
Stadtwerke Credit Monitor - build the files behind the Download menu of the dashboard.

Writes  downloads/csv/...                           the data as CSV, sorted into inputs, results and tests
        downloads/stadtwerke_data_csv.zip           the same CSV files in one package, with a README
        downloads/stadtwerke_credit_monitor.xlsx    Excel workbook: small dashboard with drop-down lists + all data
Reads   results/, data/clean/, data/extracted/corrections.csv, data/gold/gold_labels.csv, names from utility_names.py

Run:    python3 code/5_dashboard/build_downloads.py    after run_model.py or a test was run again, then python3 code/5_dashboard/build_dashboard.py
The Excel file needs openpyxl (pip install openpyxl). Without it the CSV files are still written and the old Excel file stays.
No model is run here and no result is changed. No AI in this file.
"""
import csv
import io
import json
import zipfile
import sys
from pathlib import Path

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from build_dashboard import MARK, ROOT, rows
from utility_names import utilities

OUT = ROOT / "downloads"
CL = {"medium_sized_stadtwerk": "Medium-sized Stadtwerk", "small_classic": "Small classic Stadtwerk",
      "small_wealthy": "Small wealthy Stadtwerk", "medium_regional_operator": "Medium regional operator"}
INV = {"plan": "Own plan", "1.5x": "1.5 times", "2x": "2 times", "3x": "3 times"}
CITY = {"status quo": "As today", "full retention": "All profit stays in the company", "no injections": "No new equity from the city"}
YEAR = [("Capex", "Investment"), ("G", "Grants"), ("Dep", "Depreciation"), ("EBITDA", "EBITDA"), ("Int", "Interest"), ("NP", "Profit"),
        ("Tr", "Paid to the city"), ("IF", "Internal funds"), ("Gap", "Funding gap"), ("D", "New debt, total"), ("E", "Equity"),
        ("S", "Sonderposten (grants)"), ("A", "Total assets")]
FIELD = {"total_assets": ("Total assets", "A0"), "equity": ("Equity", "E0"), "special_item_grants": ("Sonderposten for grants", "S0"),
         "bank_debt": ("Bank debt", "B0"), "cash": ("Cash", "C0"), "depreciation": ("Depreciation", "Dep0"),
         "interest_expense": ("Interest expense", "Int0"), "net_profit": ("Profit, before transfer to the city", "NP0"),
         "capex_ppe": ("Investment in fixed assets", None), "capex_intangible": ("Investment in intangible assets", None),
         "grants_received": ("Grants received", "G0"), "owner_equity_injection": ("Equity paid in by the owner", "Inj0"),
         "transfer_to_city": ("Profit paid to the city", None), "tau0": ("Share of profit paid to the city", "tau0"),
         "grant_release": ("Release of grants", "R0"), "planned_capex_per_year": ("Planned investment per year", None),
         "stated_equity_ratio_pct": ("Equity ratio stated in the report", None)}
COPY = [  # target, source, description shown in the dashboard
    ("1_inputs/corrections_by_hand.csv", "data/extracted/corrections.csv", "Values corrected by hand, with reason and date"),
    ("1_inputs/automatic_checks.csv", "data/clean/checks.csv", "Every automatic check of the inputs: pass or review"),
    ("2_results/scenarios.csv", "results/model/scenarios.csv", "One row per Stadtwerk and scenario: breach years, ratio 2035, missing equity"),
    ("2_results/actions.csv", "results/model/options.csv", "What each action of the city changes"),
    ("2_results/peer_comparison.csv", "results/model/peers.csv", "Rank, median and range within the peer group"),
    ("3_tests/ai_extraction_gold_labels.csv", "data/gold/gold_labels.csv", "Figures read by hand from 3 reports: the answer key for the AI"),
    ("3_tests/ai_extraction_scores.csv", "results/extraction/scores_long.csv", "AI value against hand-read value, field by field"),
    ("3_tests/ai_extraction_summary.csv", "results/extraction/summary.csv", "Accuracy and cost per AI model"),
    ("3_tests/ai_extraction_second_check.csv", "results/extraction/handcheck_outside_gold.csv", "Hand check of 2 more reports"),
    ("3_tests/backtest_by_stadtwerk.csv", "results/backtest/by_utility.csv", "Start one year earlier: predicted against actual ratio"),
    ("3_tests/backtest_by_group.csv", "results/backtest/by_group.csv", "Backtest error per group"),
    ("3_tests/kfw_benchmark_market.csv", "results/kfw_benchmark/market.csv", "Our model with the inputs of the KfW/PwC study: market totals"),
    ("3_tests/kfw_benchmark_groups.csv", "results/kfw_benchmark/groups.csv", "The same per PwC group"),
    ("3_tests/kfw_benchmark_variants.csv", "results/kfw_benchmark/variants.csv", "What closes the gap to PwC"),
    ("3_tests/limits_profit_and_current_assets.csv", "results/limitation_tests/utilities.csv", "Results with last year's profit, and with growing current assets"),
    ("3_tests/limits_pwc_gap.csv", "results/limitation_tests/pwc_gap.csv", "Causes of the gap to PwC, step by step")]
README = """Stadtwerke Credit Monitor - data package

1_inputs   figures from the annual reports, with page number, label, corrections and checks
2_results  results of the stress model (method: docs/model_spec.md)
3_tests    how the AI extraction and the model were tested

Amounts are in EUR million unless the column says otherwise.
Files are separated by commas and use a decimal point. A German Excel can misread the decimal point (0.25 becomes 25),
so use the Excel workbook from the dashboard there. Python, R and an English Excel read the files as they are.
This is an early warning based on published accounts and scenarios. It is not a forecast and not a credit rating.
Model version {v}, run {r}.
"""


def load():
    sample = utilities()
    out = []
    for f in sorted((ROOT / "results/model").glob("r[0-9][0-9].json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        uid = d["utility_id"]
        d.update(short=sample[uid]["short"], name=sample[uid]["name"], state=sample[uid]["state"],
                 inputs=[r for r in rows(ROOT / "data/clean/inputs" / f"{uid}.csv") if r["status"] != "meta"])
        out.append(d)
    return out


def table(header, data):
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\n")
    w.writerow(header)
    w.writerows(data)
    return b.getvalue()


def split(name):
    return name.split(", ", 1)


def first(b):
    """First year below a line, as text or year."""
    if b["start"] == "below":
        return f"below today, back in {b['year']}" if b["year"] else "below today"
    return b["year"] or "not by 2035"


def action(o):
    """Plain words for the action names of run_model.py (same wording as the dashboard)."""
    if o == "none":
        return "No action"
    if o.startswith("keep"):
        return "Keep all profit in the company"
    if o.startswith("injection"):
        return "City pays in " + o.replace("injection + ", "").replace(" (1% of assets)", " more (1% of assets)")
    a, b = o.split(" ", 2)[2].split(" -> ")
    return f"Invest less: {b} instead of {a} times today" if o.startswith("capex") else f"More grants: {b} instead of {a} of investment"


def plan_profit(d, name):
    """Text if the company's own, lower plan profit changes 'stays above 25%' into a fall below it."""
    pc = d["plan_profit_case"]
    s = pc and next((x for x in pc["scenarios"] if x["scenario"] == name), None)
    if not s or not s["summary"]["breach_25"]["year"]:
        return None
    return (f"With the company's own plan profit for {pc['plan_year']} (EUR {pc['plan_profit']:.1f}m instead of EUR {d['base']['NP0']:.1f}m; annual report, p. {pc['page_printed']}) "
            f"it falls below 25% in {s['summary']['breach_25']['year']}; ratio 2035: {100 * s['summary']['ratio_end']:.1f}%")


def csv_files(U):
    cols = ["value", "prior", "unit", "status", "rule", "page_pdf", "page_printed", "label", "note", "flags"]
    files = [("1_inputs/annual_report_figures.csv", "All figures from the 13 annual reports, with page and label",
              table(["utility_id", "stadtwerk", "fiscal_year", "field"] + cols,
                    [[d["utility_id"], d["short"], d["fiscal_year"], r["field"]] + [r[c] for c in cols] for d in U for r in d["inputs"]]))]
    keys = [k for k in U[0]["scenarios"][0]["path"][0] if k not in ("identity_err", "t", "year")]
    cases = lambda d: [("reported", s) for s in d["scenarios"]] + [("plan profit", s) for s in (d["plan_profit_case"] or {"scenarios": []})["scenarios"]]
    files.append(("2_results/year_by_year.csv", "Every model line for every year, Stadtwerk and scenario",
                  table(["utility_id", "stadtwerk", "profit_case", "investment", "city", "year"] + keys,
                        [[d["utility_id"], d["short"], c, *split(s["scenario"]), p["year"]] + [p.get(k) for k in keys]
                         for d in U for c, s in cases(d) for p in s["path"]])))
    files.append(("2_results/tornado.csv", "Equity ratio 2035 when one assumption changes",
                  table(["utility_id", "stadtwerk", "central_ratio_2035", "assumption", "low", "high", "ratio_low", "ratio_high", "swing_pp"],
                        [[d["utility_id"], d["short"], d["tornado"]["central"]] + [r[k] for k in ("assumption", "low", "high", "ratio_low", "ratio_high", "swing_pp")]
                         for d in U for r in d["tornado"]["rows"]])))
    for target, source, text in COPY:
        if (ROOT / source).exists():
            files.append((target, text, (ROOT / source).read_text(encoding="utf-8-sig")))
        else:
            print("not found, left out:", source)
    return sorted(files)


def excel(U, log, path):
    from openpyxl import Workbook
    from openpyxl.chart import LineChart, Reference
    from openpyxl.chart.shapes import GraphicalProperties
    from openpyxl.drawing.line import LineProperties
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter as L
    from openpyxl.worksheet.datavalidation import DataValidation

    fill = lambda c: PatternFill("solid", start_color=c, end_color=c)
    font = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
    DEEP, G, A, R, TINT = "0C3436", "DCEFE5", "F5AE2E", "C4302B", "E6F0FA"
    line = Border(bottom=Side(style="thin", color="D3DCDB"))
    wb = Workbook()
    names = {d["utility_id"]: d["short"] for d in U}

    def zones(ws, ref, tl):
        for cond, bg, fg in ((f"{tl}<0.2", R, "FFFFFF"), (f"{tl}<0.25", A, "12292B"), (f"{tl}>=0.25", G, "12292B")):
            ws.conditional_formatting.add(ref, FormulaRule(formula=[f"AND(ISNUMBER({tl}),{cond})"], fill=fill(bg), font=Font(color=fg), stopIfTrue=True))

    def sheet(title, intro, header, data, widths, fmt=None):
        ws = wb.create_sheet(title)
        ws["A1"], ws["A2"] = title, intro
        ws["A1"].font, ws["A2"].font = font(size=14, bold=True), font(color="4D6264")
        for j, h in enumerate(header, 1):
            c = ws.cell(4, j, h)
            c.font, c.fill, c.alignment = font(bold=True, color="FFFFFF"), fill(DEEP), Alignment(wrap_text=True, vertical="center")
        for i, r in enumerate(data, 5):
            for j, v in enumerate(r, 1):
                c = ws.cell(i, j, v)
                c.font = font()
                if fmt and fmt.get(j):
                    c.number_format = fmt[j]
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[L(j)].width = w
        ws.row_dimensions[4].height = 32
        ws.freeze_panes = "D5"
        ws.auto_filter.ref = f"A4:{L(len(header))}{4 + len(data)}"
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation, ws.page_setup.paperSize, ws.page_setup.fitToHeight = "landscape", 9, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.print_title_rows = "4:4"
        return ws

    # ---- data sheets ----
    S = []
    for d in U:
        for s in d["scenarios"]:
            m, p = split(s["scenario"])
            e = s["path"][-1]
            S.append([f"{d['short']}|{INV[m]}|{CITY[p]}", d["short"], CL[d["cluster"]], INV[m], CITY[p], d["fiscal_year"], d["base"]["ratio0"],
                      first(s["summary"]["breach_25"]), first(s["summary"]["breach_20"]), e["ratio"], e["need_25"], e["need_20"], e["net_debt_ebitda"],
                      "; ".join(x.split(". Not adjusted")[0].replace("unusual base year: ", "") for x in d["base_year_flags"]), plan_profit(d, s["scenario"])])
    Y, h = [], len(YEAR)
    for d in U:
        b = d["base"]
        for s in d["scenarios"]:
            m, p = split(s["scenario"])
            base = {"Dep": b["Dep0"], "EBITDA": b["EBITDA0"], "Int": b["Int0"], "NP": b["NP0"], "E": b["E0"], "S": b["S0"], "A": b["A0"], "Capex": b["Capex0"], "G": b["G0"]}
            for yr, z, kind in [(d["fiscal_year"], base, "annual report")] + [(q["year"], q, "model") for q in s["path"]]:
                n = len(Y) + 5
                eq, ta = L(7 + [k for k, _ in YEAR].index("E")) + str(n), L(7 + [k for k, _ in YEAR].index("A")) + str(n)
                Y.append([f"{d['short']}|{INV[m]}|{CITY[p]}|{yr}", d["short"], INV[m], CITY[p], int(yr), kind] + [z.get(k) for k, _ in YEAR]
                         + [f"={eq}/{ta}", f"=MAX(0,0.25*{ta}-{eq})", f"=MAX(0,0.2*{ta}-{eq})"])
    I = []
    for d in U:
        for r in d["inputs"]:
            if r["field"] not in FIELD:
                continue
            lab, bk = FIELD[r["field"]]
            val = float(r["value"]) if r["value"] not in ("", None) else None
            used = d["base"].get(bk) if bk else val
            if r["field"] == "capex_intangible" and val is None:
                used = 0
            st = r["status"] if val is not None else "assumed" if used is not None and r["field"] != "transfer_to_city" else "not found"
            unit = {"share": "share", "%": "%"}.get(r["unit"], "EUR m")
            mark = r["flags"].split(MARK, 1)[1].strip().split(" (checked by hand", 1)[0] if MARK in r["flags"] else r["flags"]
            I.append([f"{d['short']}|{lab}", d["short"], lab, val, used, unit, d["fiscal_year"], r["page_printed"] or r["page_pdf"], st.replace("_", " "), r["label"], r["note"], mark])
    O = []
    for d in U:
        for r in d["options"]["rows"]:
            O.append([d["short"], d["options"]["case"].replace("x, status quo", " times, as today"), action(r["option"]), int(r["breach_25"]) if r["breach_25"].isdigit() else r["breach_25"].replace("no breach", "not"), r["time_gained"].replace(">=", "at least"), r["ratio_end"], r["need_25_end"]])

    ws = wb.active
    ws.title = "Dashboard"
    ysh = sheet("Year by year", "EUR m. First row of each block: annual report. Other rows: results of the stress model (docs/model_spec.md). The last 3 columns are formulas.",
                ["Key", "Stadtwerk", "Investment", "City", "Year", "Source"] + [n for _, n in YEAR] + ["Equity ratio", "Missing equity to 25%", "Missing equity to 20%"], Y,
                [14, 20, 12, 28, 8, 14] + [12] * (h + 3), {**{j: "#,##0.00" for j in range(7, 7 + h)}, 7 + h: "0.0%", 8 + h: "#,##0.00", 9 + h: "#,##0.00"})
    ssh = sheet("Scenarios", "One row per Stadtwerk and scenario. Results of the stress model, EUR m. Ratio colours: green 25% or more, amber 20 to 25%, red under 20%.",
                ["Key", "Stadtwerk", "Classification", "Investment", "City", "Base year", "Equity ratio base year", "First year below 25%", "First year below 20%",
                 "Equity ratio 2035", "Missing equity 2035 to 25%", "Missing equity 2035 to 20%", "Net debt / EBITDA 2035", "Unusual base year", "With the company's own plan profit"], S,
                [14, 20, 24, 12, 28, 9, 12, 14, 14, 12, 14, 14, 12, 60, 60], {7: "0.0%", 10: "0.0%", 11: "#,##0.0", 12: "#,##0.0", 13: "0.0"})
    ish = sheet("Inputs", "Figures from the annual reports. AI copied them, code checked them, flagged values were reviewed by hand. 'Used by the model' differs where a figure was not found and is assumed.",
                ["Key", "Stadtwerk", "Figure", "In the report", "Used by the model", "Unit", "Year", "Page", "Status", "Label in the report", "Note", "Correction or check"], I,
                [14, 20, 34, 13, 13, 8, 7, 7, 12, 50, 50, 50], {4: "#,##0.000", 5: "#,##0.000"})
    osh = sheet("Actions", "One action at a time, tested on the lowest case (2 or 3 times investment) that falls below 25%. Ratio and missing equity in 2035, EUR m. Stadtwerke that stay above even at 3 times are not listed.",
                ["Stadtwerk", "Case", "Action", "First year below 25%", "Time gained", "Equity ratio 2035", "Missing equity 2035"], O, [20, 18, 44, 52, 26, 13, 14], {6: "0.0%", 7: "#,##0.0"})
    for w in (ysh, ssh, ish):
        w.column_dimensions["A"].hidden = True
    ny, ns, ni = 4 + len(Y), 4 + len(S), 4 + len(I)
    zones(ysh, f"{L(7 + h)}5:{L(7 + h)}{ny}", f"{L(7 + h)}5")
    zones(ssh, f"J5:J{ns}", "J5")
    zones(osh, f"F5:F{4 + len(O)}", "F5")

    tsh = wb.create_sheet("Tests")
    r = 1
    for title, src in (("Backtest: start one year earlier, predicted against actual (percent and percentage points)", "results/backtest/by_utility.csv"),
                       ("AI extraction: accuracy against figures read by hand", "results/extraction/summary.csv"),
                       ("KfW/PwC benchmark: our model with PwC's inputs, EUR bn", "results/kfw_benchmark/market.csv"),
                       ("Limits: results with growing current assets and with last year's profit", "results/limitation_tests/utilities.csv")):
        if not (ROOT / src).exists():
            continue
        T = rows(ROOT / src)
        tsh.cell(r, 1, title).font = font(size=12, bold=True)
        keep = [k for k in T[0] if not (k == "utility_id" and "name" in T[0])][:10]
        for j, k in enumerate(keep, 1):
            c = tsh.cell(r + 1, j, k.replace("_", " "))
            c.font, c.fill, c.alignment = font(bold=True, color="FFFFFF"), fill(DEEP), Alignment(wrap_text=True, vertical="center")
        for i, q in enumerate(T, r + 2):
            for j, k in enumerate(keep, 1):
                v = q[k]
                try:
                    v = float(v) if k != "utility_id" else names.get(v, v)
                    v = int(v) if isinstance(v, float) and v.is_integer() and ("breach" in k or "year" in k or k in ("until", "missed", "invented", "wrong") or k.startswith("n_")) else v
                except ValueError:
                    pass
                c = tsh.cell(i, j, v)
                c.font = font()
                if isinstance(v, float):
                    c.number_format = "0.0"
        tsh.row_dimensions[r + 1].height = 32
        r += len(T) + 4
    for j in range(1, 11):
        tsh.column_dimensions[L(j)].width = 34 if j == 1 else 18
    tsh.sheet_view.showGridLines = False

    ash = wb.create_sheet("About")
    ab = [("What this workbook is", None),
          ("Purpose", "Early warning for cities that own a Stadtwerk: when does the equity ratio fall below 25% as investment rises? Not a forecast and not a credit rating."),
          ("Where the numbers come from", "Inputs: annual reports (sheet Inputs, with page). Results: stress model in code/3_model/stress_model.py, method in docs/model_spec.md. This workbook looks results up; it does not run the model again."),
          ("Model run", f"Version {log['model_version']}, {log['run_at'].replace('T', ' ')}"),
          ("Terms", None),
          ("Equity ratio", "Equity / total assets: how much of everything the company owns is paid for with its own money. Grants (Sonderposten) are not counted as equity."),
          ("Investment, 2 times", "Every year until 2035 the company invests twice as much as in the base year. The amount stays the same each year; it does not double again and again."),
          ("Own plan", "The yearly investment the company announces in its annual report, kept for all years."),
          ("City: as today", "The city takes the same share of profit and pays in the same amount of equity as in the base year."),
          ("City: all profit stays in the company", "The city takes no profit. Extra tax on kept profit is not modelled, so this is probably too optimistic."),
          ("City: no new equity from the city", "The city takes profit as today but pays in no new equity."),
          ("Missing equity", "The amount needed in that year to lift the ratio to the line: 25% x total assets - equity."),
          ("Assumptions", None)] + [(k, f"{v['value']}: {v['source']}") for k, v in log["assumptions"].items() if "querverbund" not in k]
    for i, (a, b) in enumerate(ab, 1):
        ash.cell(i, 1, a).font = font(bold=True, size=13 if b is None else 10)
        c = ash.cell(i, 2, b)
        c.font, c.alignment = font(), Alignment(wrap_text=True, vertical="top")
        ash.cell(i, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ash.column_dimensions["A"].width, ash.column_dimensions["B"].width = 36, 110
    ash.sheet_view.showGridLines = False

    # ---- dashboard sheet ----
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 33
    for j in range(3, 14):
        ws.column_dimensions[L(j)].width = 10.5
    put = lambda ref, v, f=None, **k: (setattr(ws[ref], "value", v), setattr(ws[ref], "font", f or font()), [setattr(ws[ref], a, b) for a, b in k.items()])
    for c in range(1, 14):
        ws.cell(1, c).fill = fill(DEEP)
    put("B1", "Stadtwerke Credit Monitor", font(size=16, bold=True, color="FFFFFF"), alignment=Alignment(vertical="center"))
    ws.row_dimensions[1].height = 32
    put("B2", "Choose in the yellow cells. Everything below changes with them.", font(color="4D6264"))
    for i, (lab, v, opts) in enumerate((("Stadtwerk", "Lehrte", [d["short"] for d in U]), ("Investment, compared with today", "2 times", list(INV.values())), ("What the city does", "As today", list(CITY.values()))), 3):
        put(f"B{i}", lab, font(bold=True))
        ws.merge_cells(f"C{i}:F{i}")
        put(f"C{i}", v, font(bold=True, color="0000FF"), fill=fill("FFFF00"))
        dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=False, showErrorMessage=True)
        ws.add_data_validation(dv)
        dv.add(f"C{i}")
    KEY = '$C$3&"|"&$C$4&"|"&$C$5'
    look = lambda col: f"INDEX(Scenarios!${col}$5:${col}${ns},MATCH({KEY},Scenarios!$A$5:$A${ns},0))"
    ws.merge_cells("B7:M7")
    put("B7", f'=IFERROR(IF(ISNUMBER({look("H")}),$C$3&" falls below 25% in "&{look("H")},IF({look("H")}="not by 2035",$C$3&IF({look("O")}=""," stays above 25% until 2035"," stays above 25%, but only if the high profit continues"),$C$3&" is already below 25%")),$C$3&" reports no investment plan. Choose 1.5, 2 or 3 times.")',
        font(size=18, bold=True), alignment=Alignment(vertical="center", indent=1), fill=fill(G))
    ws.row_dimensions[7].height = 40
    low = f"MIN($C$11,{look('J')})"
    for cond, bg, fg in (('$C$11="no plan"', "E3E9E8", "12292B"), (f"IFERROR({low}<0.2,FALSE)", R, "FFFFFF"), (f'IFERROR(OR({low}<0.25,{look("O")}<>""),FALSE)', A, "12292B")):
        ws.conditional_formatting.add("B7:M7", FormulaRule(formula=[cond], fill=fill(bg), font=Font(color=fg, bold=True), stopIfTrue=True))
    ws.merge_cells("B8:M8")
    put("B8", f'=IFERROR(IF({look("N")}="","","Careful: "&{look("N")}&". One unusual year drives this result. "&{look("O")}),"")', font(color="7A4B00"), alignment=Alignment(wrap_text=True, vertical="top"))
    ws.row_dimensions[8].height = 28
    put("B10", "Key figures", font(size=12, bold=True))
    for i, (lab, col, nf) in enumerate((("Equity ratio, base year", "G", "0.0%"), ("First year below 25%", "H", "General"), ("First year below 20%", "I", "General"),
                                        ("Equity ratio 2035", "J", "0.0%"), ("Missing in 2035 to reach 25%, EUR m", "K", "#,##0.0")), 11):
        put(f"B{i}", lab, border=line)
        ws.merge_cells(f"C{i}:D{i}")
        put(f"C{i}", f'=IFERROR({look(col)},"no plan")', font(bold=True), number_format=nf, alignment=Alignment(horizontal="right"), border=line)
    zones(ws, "C11", "C11")
    zones(ws, "C14", "C14")
    put("F10", "From the annual report, EUR m", font(size=12, bold=True))
    put("J10", "Value", font(bold=True, color="4D6264"), alignment=Alignment(horizontal="right"))
    put("K10", "Page", font(bold=True, color="4D6264"), alignment=Alignment(horizontal="right"))
    for i, k in enumerate(("total_assets", "equity", "bank_debt", "net_profit", "capex_ppe", "tau0"), 11):
        lab = FIELD[k][0]
        put(f"F{i}", lab, border=line)
        for c in "GHI":
            ws[f"{c}{i}"].border = line
        m = f'MATCH($C$3&"|"&$F{i},Inputs!$A$5:$A${ni},0)'
        put(f"J{i}", f'=IF(INDEX(Inputs!$E$5:$E${ni},{m})="","not found",INDEX(Inputs!$E$5:$E${ni},{m}))', font(bold=True), number_format="0%" if k == "tau0" else "#,##0.0", alignment=Alignment(horizontal="right"), border=line)
        put(f"K{i}", f'=IF(INDEX(Inputs!$I$5:$I${ni},{m})="assumed","assumed",IF(INDEX(Inputs!$H$5:$H${ni},{m})="","calculated",INDEX(Inputs!$H$5:$H${ni},{m})))', number_format="General", alignment=Alignment(horizontal="right"), border=line)
    put("B18", "Year by year, EUR m", font(size=12, bold=True))
    for c in range(2, 14):
        ws.cell(19, c).fill, ws.cell(19, c).font = fill(DEEP), font(bold=True, color="FFFFFF")
    for j, y in enumerate(range(2025, 2036), 3):
        ws.cell(19, j, y).alignment = Alignment(horizontal="right")
    lines = [("Equity ratio", 7 + h, "0.0%")] + [(n, 7 + [k for k, _ in YEAR].index(k), "#,##0.0") for k, n in YEAR if k in ("Capex", "NP", "Tr", "D", "E", "A")] + [("Missing equity to 25%", 8 + h, "#,##0.0")]
    for i, (lab, col, nf) in enumerate(lines, 20):
        put(f"B{i}", lab, font(bold=i == 20), border=line)
        for j in range(3, 14):
            rng = f"'Year by year'!${L(col)}$5:${L(col)}${ny}"
            m = f"MATCH({KEY}&\"|\"&{L(j)}$19,'Year by year'!$A$5:$A${ny},0)"
            c = ws.cell(i, j, f'=IFERROR(IF(INDEX({rng},{m})="","",INDEX({rng},{m})),"")')
            c.font, c.number_format, c.border, c.alignment = font(bold=i == 20), nf, line, Alignment(horizontal="right")
    zones(ws, "C20:M20", "C20")
    for i, (lab, v) in enumerate((("25% warning line", .25), ("20% loan contract minimum", .2)), 28):
        put(f"B{i}", lab, font(color="4D6264"))
        for j in range(3, 14):
            c = ws.cell(i, j, v)
            c.font, c.number_format, c.alignment = font(color="4D6264"), "0%", Alignment(horizontal="right")
    ch = LineChart()
    ch.title, ch.height, ch.width = "Equity ratio until 2035", 8.5, 29
    for rw in (20, 28, 29):
        ch.add_data(Reference(ws, min_col=2, max_col=13, min_row=rw), from_rows=True, titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=3, max_col=13, min_row=19))
    for s, (c, w, dash) in zip(ch.series, (("1560AD", 38000, None), ("B57600", 19000, "dash"), ("C4302B", 19000, "dash"))):
        s.graphicalProperties.line.solidFill, s.graphicalProperties.line.width, s.smooth = c, w, False
        if dash:
            s.graphicalProperties.line.dashStyle = dash
        s.marker.symbol = "none"
    ch.y_axis.number_format, ch.y_axis.delete, ch.x_axis.delete, ch.roundedCorners = "0%", False, False, False
    ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="E3E9E8"))
    ch.legend.position, ch.legend.overlay, ch.title.overlay = "b", False, False
    ws.add_chart(ch, "B31")
    put("B49", "All 13 Stadtwerke in the same scenario", font(size=12, bold=True))
    heads = (("B", "Stadtwerk"), ("C", "Classification"), ("F", "Ratio base year"), ("H", "First year below 25%"), ("J", "Ratio 2035"), ("L", "Missing 2035, EUR m"))
    for c in range(2, 14):
        ws.cell(50, c).fill = fill(DEEP)
    for c, t in heads:
        put(f"{c}50", t, font(bold=True, color="FFFFFF"), fill=fill(DEEP), alignment=Alignment(horizontal="left" if c in "BC" else "right"))
    for a in ("C50:E50", "F50:G50", "H50:I50", "J50:K50", "L50:M50"):
        ws.merge_cells(a)
    for i, d in enumerate(sorted(U, key=lambda d: (list(CL).index(d["cluster"]), d["short"])), 51):
        put(f"B{i}", d["short"], font(bold=True), border=line)
        put(f"C{i}", CL[d["cluster"]])
        for a in ("C{0}:E{0}", "F{0}:G{0}", "H{0}:I{0}", "J{0}:K{0}", "L{0}:M{0}"):
            ws.merge_cells(a.format(i))
        m = f'MATCH($B{i}&"|"&$C$4&"|"&$C$5,Scenarios!$A$5:$A${ns},0)'
        for c, col, nf in (("F", "G", "0.0%"), ("H", "H", "General"), ("J", "J", "0.0%"), ("L", "K", "#,##0.0")):
            put(f"{c}{i}", f'=IFERROR(INDEX(Scenarios!${col}$5:${col}${ns},{m}),"no plan")', number_format=nf, alignment=Alignment(horizontal="right"))
    zones(ws, "F51:F63", "F51")
    zones(ws, "J51:J63", "J51")
    ws.conditional_formatting.add("B51:C63", FormulaRule(formula=["$B51=$C$3"], fill=fill(TINT)))
    put("B65", "Green: 25% or more. Amber: 20 to 25%, warning. Red: under 20%, a typical minimum in loan contracts (PwC, 2025, p. 22). Not a forecast and not a credit rating. Terms and sources: sheet About.", font(color="4D6264", size=9))
    ws.page_setup.paperSize, ws.page_setup.fitToHeight, ws.print_area = 9, 1, "A1:M65"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.freeze_panes = "A6"
    wb.save(path)


def main():
    U = load()
    log = json.loads((ROOT / "results/model/run_log.json").read_text(encoding="utf-8"))
    files = csv_files(U)
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT / "stadtwerke_data_csv.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", README.format(v=log["model_version"], r=log["run_at"].replace("T", " ")))
        for name, _, text in files:
            (OUT / "csv" / name).parent.mkdir(parents=True, exist_ok=True)
            (OUT / "csv" / name).write_text(text, encoding="utf-8-sig")
            z.writestr(name, text.encode("utf-8-sig"))
    (OUT / "files.json").write_text(json.dumps([[n, t] for n, t, _ in files], indent=1), encoding="utf-8")
    try:
        excel(U, log, OUT / "stadtwerke_credit_monitor.xlsx")
        x = "Excel workbook written"
    except ImportError:
        x = "Excel workbook NOT updated: openpyxl is missing (pip install openpyxl)"
    print(f"downloads/: {len(files)} CSV files, {x}")


if __name__ == "__main__":
    main()
