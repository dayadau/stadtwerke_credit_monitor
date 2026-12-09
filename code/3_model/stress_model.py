"""
Stadtwerke Credit Monitor - the stress model itself (docs/model_spec.md, v6).

This file holds ONLY the model:
  1. read one utility's input file          data/clean/inputs/<utility_id>.csv
     (written by derive_fields.py; layout in docs/data_dictionary.md, section 1c)
  2. apply the defaults for missing inputs  model_spec.md section 4.2 / data_dictionary.md section 2a
  3. run the yearly loop                    model_spec.md Table 8, Eq. (1)-(16)
  4. compute the yearly outputs             Table 9, and the breach years, Section 5.5 / Eq. (18)

Scenarios, options, solve-for, tornado, backtest and peers are in run_model.py.
The test cases of model_spec.md Section 9 are in test_stress_model.py.

Rule for the whole tool: AI reads and writes, code calculates, humans decide.
There is no AI in this file. Every number comes from the input file (with page and status)
or from ASSUMPTIONS below (with its source). Symbols in the comments follow Table 8 of the spec.
Python standard library only.
"""
import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
INPUT_DIR = ROOT / "data" / "clean" / "inputs"
VERSION = "2.1 (model_spec v6)"

# ---------------------------------------------------------------------------
# Assumptions (model_spec.md Table 3): name -> (base value, source)
# ---------------------------------------------------------------------------
ASSUMPTIONS = {
    "X_warning": (0.25, "PwC (2025, p. 22, fn. 8): 20% covenant + 5% buffer"),
    "X_covenant": (0.20, "PwC (2025, p. 22, fn. 8; p. 30): typical minimum in loan contracts"),
    "i_new": (0.0395, "Deutsche Bundesbank (2026), series SUD154, October 2026 (provisional)"),
    "useful_life": (35, "StromNEV / GasNEV Anlage 1, one blended life (model_spec section 3.1)"),
    "e_new_factor": (1.0, "e_new = e, today's EBITDA per euro of assets (own report)"),
    "m_central": (2.0, "KfW/PwC path rises ~3x to 2033-34 (PwC, 2025, p. 2; p. 15); central case 2x"),
    "horizon_end": (2035, "About 85% of the equity need falls by 2035 (PwC, 2025, p. 22)"),
    "tax_shield_querverbund": (0.30, "Weichel & Welling (2025): tax saving ~30% of the losses"),
    "tau_default": (0.90, "PwC (n.d., pp. 27-28); PwC (2017, pp. 28-29): median payout 89-100%"),
    "g_default": (0.05, "PwC (2025, p. 18): grid share of grants"),
}
LINES = (ASSUMPTIONS["X_warning"][0], ASSUMPTIONS["X_covenant"][0])   # X = 25% and 20%


def a(name):
    """Base value of an assumption."""
    return ASSUMPTIONS[name][0]


# Inputs without which a utility cannot be modelled (data_dictionary.md section 2a, rows 1-2, 6-8, 10)
CORE_REQUIRED = ["total_assets", "equity", "depreciation", "interest_expense", "net_profit", "capex_ppe"]


class CannotModel(Exception):
    """A core input is missing: the utility is replaced by its cluster reserve (sampling_method.md)."""


# ---------------------------------------------------------------------------
# 1. Base-year values (model_spec.md Tables 6 and 7)
# ---------------------------------------------------------------------------
@dataclass
class Base:
    utility_id: str
    fiscal_year: int        # base year (subscript 0)
    A0: float               # total assets
    E0: float               # equity
    S0: float               # Sonderposten
    B0: Optional[float]     # bank debt (None = not found: debt outputs n/a)
    C0: Optional[float]     # cash (None = not found: net debt / EBITDA n/a)
    Dep0: float             # depreciation
    Int0: float             # interest expense
    NP0: float              # profit after tax, before profit transfer
    Capex0: float           # capex PPE + intangible
    g: float                # grant rate G0 / Capex0 (5% if grants not found)
    Inj0: float             # owner equity injection
    tau0: float             # transfer share (section 4.1; 90% default)
    QV0: Optional[float] = None          # Querverbund losses covered by the city
    qv_direction: Optional[str] = None   # city_to_sw / sw_to_city / internal
    R0_rep: Optional[float] = None       # reported release of the Sonderposten
    Capex_plan: Optional[float] = None   # planned capex per year
    cluster: str = ""
    input_status: Dict[str, str] = field(default_factory=dict)   # found / calculated / assumed / n/a
    notes: List[str] = field(default_factory=list)

    # Derived values (Table 7)
    @property
    def EBITDA0(self):          # NP0 + Int0 + Dep0, after tax
        return self.NP0 + self.Int0 + self.Dep0

    @property
    def e(self):                # EBITDA per euro of assets today
        return self.EBITDA0 / self.A0

    @property
    def G0(self):               # grants in the base year (g * Capex0 if assumed)
        return self.g * self.Capex0

    @property
    def OL0(self):              # other liabilities and provisions, held constant
        return self.A0 - self.E0 - self.S0 - (self.B0 or 0.0)

    @property
    def ratio0(self):
        return self.E0 / self.A0

    def R0(self, L):            # yearly release of the existing Sonderposten
        return self.R0_rep if self.R0_rep is not None else self.S0 / L

    @property
    def last_year(self):
        return a("horizon_end")


def read_input_file(path):
    """Read data/clean/inputs/<utility_id>.csv into {field: row}."""
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return {r["field"]: r for r in csv.DictReader(f)}


def _num(s):
    return float(s) if s not in (None, "") else None


def base_from_rows(rows, column="value", utility_id=None):
    """Build the base year from an input file. column="prior" builds the year before
    (used by the backtest). Applies the defaults of model_spec.md section 4.2."""
    status, notes = {}, []

    def meta(k):
        r = rows.get(k)
        return r["value"] if r else ""

    def get(k):
        """(value, status) from the chosen column; a missing value counts as not_found."""
        r = rows.get(k)
        if not r:
            return None, "not_found"
        v = _num(r.get(column))
        st = r.get("status", "")
        return (v, st) if v is not None and st != "not_found" else (None, "not_found")

    uid = utility_id or meta("utility_id")
    fy = int(meta("fiscal_year")) - (1 if column == "prior" else 0)

    missing = [k for k in CORE_REQUIRED if get(k)[0] is None]
    if missing:
        raise CannotModel(f"{uid} ({column}): core input missing: {', '.join(missing)}")
    vals = {}
    for k in CORE_REQUIRED:
        vals[k], status[k] = get(k)

    # Optional inputs with their defaults (data_dictionary.md section 2a)
    S0, st = get("special_item_grants")
    vals["S0"], status["special_item_grants"] = (S0, st) if S0 is not None else (0.0, "assumed")
    B0, st = get("bank_debt")
    status["bank_debt"] = st if B0 is not None else "n/a"
    C0, st = get("cash")
    status["cash"] = st if C0 is not None else "n/a"
    ci, st = get("capex_intangible")
    capex_int, status["capex_intangible"] = (ci, st) if ci is not None else (0.0, "assumed")
    capex0 = vals["capex_ppe"] + capex_int

    G0, st = get("grants_received")
    if G0 is not None and capex0 > 0:
        g, status["grants_received"] = G0 / capex0, st
    else:
        g, status["grants_received"] = a("g_default"), "assumed"
        notes.append("grant rate g = 5% assumed (grants not found); 20% tested in the tornado")

    inj, st = get("owner_equity_injection")
    inj, status["owner_equity_injection"] = (inj, st) if inj is not None else (0.0, "assumed")

    # tau0: rules 1-3 are done in derive_fields.py; rule 4 (90% default) here.
    # Always the base-year share, also for the prior-year backtest.
    r_tau = rows.get("tau0") or {}
    tau, st = _num(r_tau.get("value")), r_tau.get("status", "not_found")
    if tau is not None and st in ("reported", "calculated", "found"):
        status["tau0"] = st
    else:
        tau, status["tau0"] = a("tau_default"), "assumed"
        notes.append("transfer share tau0 = 90% assumed (rule 4, model_spec section 4.1)")

    qv, st = get("city_loss_compensation")
    status["city_loss_compensation"] = st if qv is not None else "n/a"
    rel, st = get("grant_release")
    status["grant_release"] = st if rel is not None else "assumed (S0 / L)"
    plan, st = get("planned_capex_per_year") if column == "value" else (None, "not_found")
    status["planned_capex_per_year"] = st if plan is not None else "n/a"

    return Base(utility_id=uid, fiscal_year=fy, A0=vals["total_assets"], E0=vals["equity"], S0=vals["S0"],
                B0=B0, C0=C0, Dep0=vals["depreciation"], Int0=vals["interest_expense"], NP0=vals["net_profit"],
                Capex0=capex0, g=g, Inj0=inj, tau0=tau, QV0=qv, qv_direction=meta("qv_direction") or None,
                R0_rep=rel, Capex_plan=plan, cluster=meta("cluster"), input_status=status, notes=notes)


def load_base(utility_id, column="value", input_dir=INPUT_DIR):
    return base_from_rows(read_input_file(Path(input_dir) / f"{utility_id}.csv"), column, utility_id)


# ---------------------------------------------------------------------------
# 2. The yearly loop (model_spec.md Table 8, Eq. (1)-(16))
# ---------------------------------------------------------------------------
def project(b, m=None, tau=None, inj=None, L=None, i=None, e_new_factor=None, Q=0.0, g=None,
            years=None, capex_path=None, grants_path=None):
    """Run the yearly loop. Settings left as None take the base case (status quo, Table 3).
    capex_path / grants_path replace Eq. (1) / (2) year by year (used by the backtest).
    Returns one dict per projection year t = 1..T."""
    m = a("m_central") if m is None else m
    tau = b.tau0 if tau is None else tau
    inj = b.Inj0 if inj is None else inj
    L = a("useful_life") if L is None else L
    i = a("i_new") if i is None else i
    e_new = b.e * (a("e_new_factor") if e_new_factor is None else e_new_factor)
    g = b.g if g is None else g
    T = years if years is not None else a("horizon_end") - b.fiscal_year
    R0 = b.R0(L)
    B0 = b.B0 or 0.0

    A, E, S, D = b.A0, b.E0, b.S0, 0.0      # start values (Section 5.1)
    A_op, XC = b.A0, 0.0                     # assets without spare cash; spare cash XC (D9, 7 Dec 2026)
    sum_extra_capex = 0.0                    # sum_{s<t} (Capex_s - Capex_0)
    sum_extra_grants = 0.0                   # sum_{s<t} (G_s - g * Capex_0)
    path = []
    for t in range(1, T + 1):
        Capex = capex_path[t - 1] if capex_path else m * b.Capex0      # (1)
        G = grants_path[t - 1] if grants_path else g * Capex             # (2)
        Dep = b.Dep0 + sum_extra_capex / L                               # (3)
        Rel = sum_extra_grants / L                                       # (4)
        Base_t = (A_op - b.A0) - (S - b.S0)                              # (5) end of t-1; spare cash earns nothing
        EBITDA = b.EBITDA0 + e_new * Base_t                              # (6)
        PBI = EBITDA - Dep + Rel                                         # (7)
        Int = max(0.0, b.Int0 + i * D)                                   # (8) D = D_{t-1}; never below 0
        NP = PBI - Int - Q                                               # (9)
        Tr = tau * max(0.0, NP)                                          # (10)
        IF = NP + Dep - R0 - Rel - Tr                                    # (11)
        Gap = Capex - G - IF - inj                                       # (12)
        net = D - XC + Gap                                               # (13) new debt before the floor
        D = max(net, -B0)                                                #      bank debt B0 + D cannot fall below 0 ...
        XC = D - net                                                     #      ... what is left over is spare cash
        E = E + NP - Tr + inj                                            # (14)
        S = S + G - R0 - Rel                                             # (15)
        A_op = A_op + Capex - Dep                                        # (16)
        A = A_op + XC                                                    #      total assets incl. spare cash
        sum_extra_capex += Capex - b.Capex0
        sum_extra_grants += G - g * b.Capex0

        identity_err = A - (E + S + B0 + D + b.OL0)                      # (17), test T1
        assert abs(identity_err) < 1e-6, f"{b.utility_id} year {b.fiscal_year + t}: balance sheet off by {identity_err}"
        bank = B0 + D if b.B0 is not None else None
        nd_ebitda = ((bank - b.C0 - XC) / EBITDA if bank is not None and b.C0 is not None and EBITDA > 0 else None)
        path.append({
            "year": b.fiscal_year + t, "t": t, "Capex": Capex, "G": G, "Dep": Dep, "Rel": Rel, "Base": Base_t,
            "EBITDA": EBITDA, "PBI": PBI, "Int": Int, "NP": NP, "Tr": Tr, "IF": IF, "Gap": Gap, "D": D,
            "E": E, "S": S, "A": A, "spare_cash": XC,
            # Table 9
            "ratio": E / A, "ratio_S": (E + S) / A,
            "need_25": max(0.0, LINES[0] * A - E), "need_20": max(0.0, LINES[1] * A - E),
            "bank_debt": bank, "net_debt_ebitda": nd_ebitda, "identity_err": identity_err,
        })
    return path


# ---------------------------------------------------------------------------
# 3. Breach years and summary (model_spec.md Section 5.5, Eq. (18))
# ---------------------------------------------------------------------------
def breach(b, path, X):
    """Breach year for line X (if the ratio starts above X) or recovery year (if it starts below).
    'censored' = nothing happened by the last year, so only '>= n' can be said."""
    last = path[-1]["year"]
    if b.ratio0 >= X:
        yr = next((p["year"] for p in path if p["ratio"] < X), None)
        return {"line": X, "start": "above", "event": "breach", "year": yr, "censored": yr is None,
                "headroom_years": (yr - b.fiscal_year) if yr else (last + 1 - b.fiscal_year),
                "label": str(yr) if yr else f"no breach by {last}"}
    need0 = X * b.A0 - b.E0
    yr = next((p["year"] for p in path if p["ratio"] >= X), None)
    return {"line": X, "start": "below", "event": "recovery", "year": yr, "censored": yr is None,
            "need_today": need0, "headroom_years": 0,
            "label": f"already below (EUR {need0:.1f}m needed today); recovery {yr or f'not by {last}'}"}


def time_gained(base_br, option_br):
    """Years gained by an option against the case without action (same line).
    Returns (value, label). For a breach: later is better; for a recovery: earlier is better."""
    if base_br["censored"]:
        return None, "- (no event without action)"
    if base_br["event"] == "breach":
        if option_br["censored"]:
            n = option_br["headroom_years"] - base_br["headroom_years"]
            return n, f">= {n} years"
        n = option_br["year"] - base_br["year"]
    else:
        if option_br["censored"]:
            return None, "no recovery by the end (worse)"
        n = base_br["year"] - option_br["year"]
    return n, f"{n} year" + ("" if abs(n) == 1 else "s")


def year_value(path, year, key):
    p = next((p for p in path if p["year"] == year), None)
    return p[key] if p else None


def summarise(b, path):
    """Headline numbers of one run (model_spec.md Table 12)."""
    low = min(path, key=lambda p: p["ratio"])
    last = path[-1]["year"]
    return {
        "breach_25": breach(b, path, LINES[0]), "breach_20": breach(b, path, LINES[1]),
        "ratio_2030": year_value(path, 2030, "ratio"), "ratio_end": path[-1]["ratio"], "end_year": last,
        "ratio_S_end": path[-1]["ratio_S"],
        "need_25_2030": year_value(path, 2030, "need_25"), "need_25_end": path[-1]["need_25"],
        "need_20_2030": year_value(path, 2030, "need_20"), "need_20_end": path[-1]["need_20"],
        "net_debt_ebitda_end": path[-1]["net_debt_ebitda"], "new_debt_end": path[-1]["D"],
        "assets_end": path[-1]["A"],
        "lowest_ratio": low["ratio"], "lowest_ratio_year": low["year"],
    }
