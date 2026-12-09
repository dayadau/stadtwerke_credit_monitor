"""
Tests for the stress model (docs/model_spec.md Section 9, Table 17, plus the input defaults of Section 4.2).

Run:  python code/4_tests/test_stress_model.py        (or: python -m unittest discover code/4_tests)
Python standard library only (unittest).

What is tested:
  T1  balance sheet adds up (Eq. 17) in every year of every run
  T2  steady state: ratio stays at 30.0%, no new debt
  T3  hand case of Section 8: 28.26% / 27.23% / 26.69%
  T4  direction checks: raising i, tau, m, Q lowers the 2035 ratio; raising Inj, e_new raises it
  T5  longer useful life -> higher 2035 ratio (28.3% vs 29.5%)
  T7  no debt left: bank debt and interest stay >= 0, spare money becomes cash, ratio <= 100% (D9, 7 Dec)
  D1  tau0 uses the latest year only (7 Dec)
  Spec  the printed result tables of the made-up utility (Tables 13, 14, 15) are reproduced
  Inputs  defaults for missing inputs (section 4.2): g = 5%, tau0 = 90%, Inj0 = 0, no bank debt,
          missing core field -> CannotModel; prior-year column for the backtest
T6 (legacy check of v1) is history only and not repeated.
"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from stress_model import Base, CannotModel, base_from_rows, project, read_input_file, summarise  # noqa: E402
import run_model  # noqa: E402
from derive_fields import Val, transfer_rules  # noqa: E402

DEMO = Path(__file__).resolve().parents[2] / "data" / "clean" / "inputs" / "_demo_musterstadtwerk.csv"


def demo():
    """Made-up utility of model_spec Section 8 (built in code, so the tests do not depend on files)."""
    return Base(utility_id="demo", fiscal_year=2025, A0=100, E0=30, S0=10, B0=40, C0=5, Dep0=5, Int0=2, NP0=3,
                Capex0=10, g=0.10, Inj0=1, tau0=0.5)


def pct(x, nd=1):
    return round(100 * x, nd)


class T1Identity(unittest.TestCase):
    def test_every_run_adds_up(self):
        b = demo()
        for m in (1.0, 1.5, 2.0, 3.0):
            for tau in (0.0, 0.5, 1.0):
                for inj in (0.0, 1.0):
                    for L in (20, 35, 45):
                        for p in project(b, m=m, tau=tau, inj=inj, L=L, Q=0.5):
                            self.assertLess(abs(p["identity_err"]), 1e-6)


class T2SteadyState(unittest.TestCase):
    def test_ratio_constant_no_new_debt(self):
        b = Base(utility_id="t2", fiscal_year=2025, A0=100, E0=30, S0=0, B0=40, C0=0, Dep0=5, Int0=2, NP0=3,
                 Capex0=5, g=0.0, Inj0=0, tau0=1.0, R0_rep=0.0)
        for p in project(b, m=1.0):
            self.assertAlmostEqual(p["ratio"], 0.30, places=12)
            self.assertAlmostEqual(p["D"], 0.0, places=12)


class T3HandCase(unittest.TestCase):
    def test_section_8(self):
        path = project(demo())
        self.assertEqual([pct(p["ratio"], 2) for p in path[:3]], [28.26, 27.23, 26.69])
        y1 = path[0]   # Table 16, year 1
        for key, val in {"Capex": 20, "G": 2, "Dep": 5, "Rel": 0, "EBITDA": 10, "NP": 3, "Tr": 1.5,
                         "IF": 6.2143, "Gap": 10.7857, "E": 32.5, "S": 11.7143, "A": 115}.items():
            self.assertAlmostEqual(y1[key], val, places=4, msg=key)
        self.assertEqual(pct(y1["ratio_S"], 2), 38.45)


class T4Directions(unittest.TestCase):
    def test_signs(self):
        b = demo()
        base = project(b)[-1]["ratio"]
        for kw in (dict(i=0.05), dict(tau=0.9), dict(m=3.0), dict(Q=0.5)):
            self.assertLess(project(b, **kw)[-1]["ratio"], base, msg=str(kw))
        for kw in (dict(inj=2.0), dict(e_new_factor=1.5)):
            self.assertGreater(project(b, **kw)[-1]["ratio"], base, msg=str(kw))


class T5UsefulLife(unittest.TestCase):
    def test_longer_life_higher_ratio(self):
        b = demo()
        r20, r45 = project(b, L=20)[-1]["ratio"], project(b, L=45)[-1]["ratio"]
        self.assertEqual((pct(r20), pct(r45)), (28.3, 29.5))


class T7NoNegativeDebt(unittest.TestCase):
    def test_spare_money_becomes_cash(self):
        for B0 in (0.0, 5.0, None):      # no debt / little debt / bank debt not found
            b = Base(utility_id="t7", fiscal_year=2025, A0=100, E0=80, S0=0, B0=B0, C0=5, Dep0=8, Int0=0.1, NP0=5,
                     Capex0=2, g=0.0, Inj0=0, tau0=0.0, R0_rep=0.0)
            path = project(b, m=1.0)
            for p in path:
                self.assertGreaterEqual((B0 or 0.0) + p["D"], -1e-9)
                self.assertGreaterEqual(p["Int"], 0.0)
                self.assertLessEqual(p["ratio"], 1.0)
            self.assertGreater(path[-1]["spare_cash"], 0.0)


class D1LatestYearOnly(unittest.TestCase):
    def test_prior_year_dividend_is_ignored(self):
        """Neubrandenburg: nothing paid in 2025, EUR 3.825m in 2024 -> tau0 = 0, not 50%."""
        F = {"net_profit": Val(7.285, 0.154, "found")}
        hp = {"h_appropriation": {"status": "found", "value_current": "0", "value_prior": "-3.825", "unit": "TEUR"}}
        self.assertEqual(transfer_rules(F, hp, None)[1].cur, 0.0)


class SpecTables(unittest.TestCase):
    """The printed numbers of model_spec Tables 13-15 must come out of the code."""

    def test_table_13_scenarios(self):
        b = demo()
        expected = {  # (m, tau, inj): ratio 2030, ratio 2035, 25% line, 20% line, need 25% 2035, ND/EBITDA 2035
            (1.5, 0.5, 1): (30.3, 34.3, "no breach by 2035", "no breach by 2035", 0.0, 4.6),
            (2.0, 0.5, 1): (26.6, 29.2, "no breach by 2035", "no breach by 2035", 0.0, 5.6),
            (2.0, 0.0, 1): (33.2, 43.6, "no breach by 2035", "no breach by 2035", 0.0, 3.9),
            (2.0, 0.5, 0): (23.5, 24.6, "2028", "no breach by 2035", 0.9, 6.1),
            (3.0, 0.5, 1): (21.5, 23.2, "2027", "no breach by 2035", 5.9, 6.7),
            (3.0, 0.5, 0): (19.1, 19.8, "2027", "2029", 16.8, 7.1),
        }
        for (m, tau, inj), exp in expected.items():
            s = summarise(b, project(b, m=m, tau=tau, inj=inj))
            got = (pct(s["ratio_2030"]), pct(s["ratio_end"]), s["breach_25"]["label"], s["breach_20"]["label"],
                   round(s["need_25_end"], 1), round(s["net_debt_ebitda_end"], 1))
            self.assertEqual(got, exp, msg=f"m={m}, tau={tau}, inj={inj}")

    def test_table_14_options_and_solve_for(self):
        b = demo()
        opt = run_model.option_table(b)
        self.assertEqual(opt["case"], "3x, status quo")
        got = [(o["breach_25"], o["time_gained"], round(o["need_25_end"], 1)) for o in opt["rows"]]
        self.assertEqual(got, [("2027", "-", 5.9), ("no breach by 2035", ">= 9 years", 0.0),
                               ("2028", "1 year", 0.0), ("no breach by 2035", ">= 9 years", 0.0),
                               ("2027", "0 years", 8.6)])
        sf = run_model.solve_for(b, 3.0)["25"]
        self.assertEqual(round(sf["min_injection_per_year"], 2), 2.55)
        self.assertEqual(pct(sf["max_transfer_share"]), 13.5)

    def test_table_15_tornado(self):
        rows = {r["assumption"]: r for r in run_model.tornado(demo())["rows"]}
        expected = {"transfer share tau": (43.6, 16.9), "EBITDA per euro of new assets e_new": (22.9, 35.6),
                    "capex multiplier m": (34.3, 23.2), "Sonderposten in equity": (29.2, 40.1),
                    "injection Inj": (24.6, 33.9), "interest rate i": (30.1, 28.3), "useful life L": (28.3, 29.5)}
        for name, (lo, hi) in expected.items():
            self.assertEqual((pct(rows[name]["ratio_low"]), pct(rows[name]["ratio_high"])), (lo, hi), msg=name)


class InputDefaults(unittest.TestCase):
    """model_spec section 4.2 / data_dictionary section 2a, on copies of the demo input file."""

    def rows(self, drop=(), change=None):
        rows = read_input_file(DEMO)
        for k in drop:
            rows[k] = {**rows[k], "value": "", "prior": "", "status": "not_found"}
        for k, v in (change or {}).items():
            rows[k] = {**rows[k], **v}
        return rows

    def test_demo_file_equals_code_demo(self):
        b = base_from_rows(read_input_file(DEMO))
        self.assertEqual(pct(project(b)[-1]["ratio"]), 29.2)
        self.assertEqual(b.input_status["grant_release"], "assumed (S0 / L)")

    def test_grants_missing_gives_5_percent(self):
        b = base_from_rows(self.rows(drop=["grants_received"]))
        self.assertEqual((b.g, b.input_status["grants_received"]), (0.05, "assumed"))
        names = [r["assumption"] for r in run_model.tornado(b)["rows"]]
        self.assertIn("grant rate g (assumed)", names)

    def test_tau_missing_gives_90_percent(self):
        b = base_from_rows(self.rows(drop=["tau0"]))
        self.assertEqual((b.tau0, b.input_status["tau0"]), (0.90, "assumed"))

    def test_injection_missing_gives_0(self):
        b = base_from_rows(self.rows(drop=["owner_equity_injection"]))
        self.assertEqual((b.Inj0, b.input_status["owner_equity_injection"]), (0.0, "assumed"))

    def test_bank_debt_missing_ratio_runs_debt_outputs_na(self):
        b = base_from_rows(self.rows(drop=["bank_debt"]))
        path = project(b)
        self.assertEqual(pct(path[-1]["ratio"]), 29.2)        # equity ratio does not depend on B0
        self.assertIsNone(path[-1]["net_debt_ebitda"])

    def test_core_missing_cannot_model(self):
        with self.assertRaises(CannotModel):
            base_from_rows(self.rows(drop=["net_profit"]))

    def test_prior_column_for_backtest(self):
        prior = {"total_assets": "95", "equity": "28", "special_item_grants": "9.5", "bank_debt": "38",
                 "cash": "4", "depreciation": "5", "interest_expense": "2", "net_profit": "2.8", "capex_ppe": "10",
                 "capex_intangible": "0", "grants_received": "1", "owner_equity_injection": "1"}
        rows = self.rows(change={k: {"prior": v} for k, v in prior.items()})
        bp = base_from_rows(rows, column="prior")
        self.assertEqual((bp.fiscal_year, bp.A0, bp.tau0), (2024, 95.0, 0.5))
        bt = run_model.backtest(rows, base_from_rows(rows))
        self.assertIn("error_pp", bt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
