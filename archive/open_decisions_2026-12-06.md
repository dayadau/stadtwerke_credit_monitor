# Open decisions - 6 Dec 2026 (for Daya)

> **Note on paths (8 Dec 2026, late evening):** the folders were reorganised. This file keeps the paths that were valid when each entry was written. New places: `README.md`, section "Old and new paths".

Written by Claude on 6 Dec, about 19:50, after a consistency check of all files; updated about 20:05 after the full extraction run. Nothing here has been changed in the code, the prompt, the data dictionary rules or the gold labels: these points change results, so you decide. After deciding, write one line per point in `docs/decisions.md`.

**How the numbers were made:** Claude ran `derive_fields.py`, `check_inputs.py` and `run_model.py` in a scratch copy, on the Haiku outputs of all 14 reports and the Sonnet outputs of the 3 gold reports. They are a dry run, not results. "Central case" = capex 2x, status quo.

## State after the full run (20:00)

All 14 reports were read by Haiku 5.5 for USD 0.14 in total. `derive_fields.py` and `check_inputs.py` ran as well. **8 of 14 utilities are ready for the model.** The stress model itself has not been run in your folder yet.

**Fix list (no decision needed, you confirm in the PDF):**

| Utility | Problem | Fix |
|---|---|---|
| **Gunzenhausen (r15)** | **A loss reads as a profit.** The report prints "Jahresfehlbetrag 740.356,87" without a minus (PDF p. 11); the prior-year profit has one. The AI copied it as printed. The equity roll-forward check caught it: equity fell by exactly this amount | `corrections.csv`: net_profit -740.356,87, prior year 158.975,46 |
| Gunzenhausen (r15) | Interest and capex missing (page 10 was not selected; asset schedule not in the PDF) | interest_expense 92.027,63 (p. 10); capex TEUR 2,021, prior year 1,804 (p. 3, text) |
| Speyer (r14) | The AI answer was cut off at 16,000 tokens, so the last fields are missing | `python3 code/extract_llm.py --model anthropic/claude-haiku-5.5 --ids r14 --max-tokens 32000 --overwrit` |
| Kleve (r16) | Capex missing: the page finder kept the grid-segment schedules but not the company schedule (PDF pp. 19-21). The AI rightly refused the segment tables | Read the Sachanlagen additions on p. 20; plausibility: TEUR 7,548 total investment (p. 2) |
| Ettlingen (r02) | Equity injection "0,00" under a wrong "T€" header | `review_decisions.csv`: accepted, zero is zero in any unit |
| Ribnitz-Damgarten (r08) | A side field (Aufzinsung) without a unit blocks the utility | Check it together with D5, then accept |
| EEV (r37) | Capex missing | D3 |

**Then run, in this order.** The options matter: without `--raw`, `derive_fields.py` reads only an old test file of 5 Dec; without `--worksheet`, Velten is not compared with your hand-screened values.

```bash
python3 code/find_pages.py        # restores the full run record (now only r50 is in find_pages_run.json)
python3 code/derive_fields.py --raw data/extracted/raw/anthropic_claude-haiku-5.5
python3 code/check_inputs.py --worksheet data/sampling/candidates_worksheet_handcheck_20261205.csv
python3 code/run_model.py         # after D1, D2, D3 and D9
```

## Overview

| # | Decision | Changes | Recommendation | When |
|---|---|---|---|---|
| D1 | How to measure the share of profit the city takes (tau) | data dictionary 14, spec 4.1, `derive_fields.py`, all results | Latest profit decision counts | Before the model run |
| D2 | One bad or unusual base year (Ettlingen) | Spec, results, limitations | Keep one base year, add Ettlingen's own plan, show a range | Before the model run |
| D3 | EEV Energie-Ems-Vechte in the stress test? | Sample, peers, report | Keep in the gold set, leave out of the stress results | Before the model run |
| D4 | The 10 AI-vs-label disagreements, and the label edits of this afternoon | Accuracy figure, report | Check all 10 in the PDF; report both scores | Mon 7 Dec, first |
| D5 | Which 2 utilities to hand-check outside the gold set | Validation | Ribnitz-Damgarten (r08) and Lehrte (r11) | Mon 7 Dec |
| D6 | Measure prompt v2 against v2.1? | AI-workflow evidence | Yes, about USD 0.03 | Mon 7 Dec |
| D7 | Demo utility | Spec 7-8, dashboard, report | Neubrandenburg | Mon 7 Dec |
| D8 | Which backtest | `run_model.py`, plan 7-8 Dec | The built one, with one requirement removed | Mon 7 Dec |
| D9 | Equity ratio above 100% (Velten) | Spec Eq. (13), (16), (17), `stress_model.py`, tests | Debt cannot fall below zero; spare money stays as cash | **Before the model run** |

---

## D1. How do we measure the share of profit the city takes?

**Problem.** Haiku and Sonnet have the same accuracy score, but they give **opposite headlines for Neubrandenburg**:

| Input from | tau (share of profit paid out) | Equity ratio 2035 | Falls below 25% |
|---|---|---|---|
| Haiku | 50% | 24.4% | 2031 |
| Sonnet | 0% | 32.8% | no breach by 2035 |

**Why.** The report shows no dividend in 2025, EUR 3.825m paid in 2024, and a proposal to keep the 2025 profit (PDF p. 19 and p. 14). Haiku copied the 2024 payment into the prior-year slot of `h_appropriation`; Sonnet left that slot empty. The code then divides 3.825 by the 2024 profit of 0.154, caps it at 100%, and averages it with 0% -> 50%. But a dividend paid in 2024 comes from the 2023 profit, so this division mixes two years.

**Argument.** The gold set did not catch this because `h_appropriation` was not labelled. tau is among the most sensitive inputs (15.6 pp swing for Neubrandenburg), so it must not depend on which AI model read the report. In the full run only Neubrandenburg is affected: the other two-year averages come from profit transfer agreements, where the share is 100% in both years.

| Option | Pros | Cons |
|---|---|---|
| **A. Latest profit decision counts (recommended).** Use only the base-year decision; no average with the prior year | Same result from both AI models; matches the word "status quo"; easy to explain | One year can be untypical. 0% is the optimistic end for Neubrandenburg, so always show the tau sensitivity next to it |
| B. Two-year total: dividends paid / profits of both years = 51% | Smoother, more cautious; also the same from both models | Still mixes years (2023 dividend, 2024 profit) |
| C. 90% for everyone | Most cautious, fully comparable | Ignores what the report says; Neubrandenburg would breach 25% in 2028 |
| D. Keep as is | No work | Result depends on the AI model |

**If A:** small change in `transfer_rules()` in `derive_fields.py`, data dictionary field 14, model_spec section 4.1. About 20 minutes with a test.

## D2. One bad or unusual base year (Ettlingen)

**Problem.** The model freezes one year and runs it to 2035. Ettlingen had a loss in 2025 (EUR -0.49m; 2024: +0.43m) and unusually high capex (EUR 15.7m; 2024: 9.7m). Central case: equity ratio 37.6% -> 11.9%, below 25% in 2028. That is a hard statement about a real company, built on one year.

**What the dry run shows:**

| Variant | Ratio 2035 | Below 25% |
|---|---|---|
| Base case (2x of 2025 capex) | 11.9% | 2028 |
| Average profit of 2024 and 2025 | 14.2% | 2028 |
| Average capex of 2024 and 2025, then 2x | 15.2% | 2029 |
| Ettlingen's own 2026 plan (EUR 21.1m = 1.34x) | 18.2% | 2030 |

So the exact year moves, but a breach between 2028 and 2030 holds in all four.

| Option | Pros | Cons |
|---|---|---|
| **A. Keep one base year for all; enter Ettlingen's plan by hand; show a range (recommended)** | Same rule for everyone; uses the company's own plan; honest range | The plan is the sum of 3 group companies (TEUR 11,372 + 8,322 + 1,420; PDF p. 28), before consolidation, so possibly a little too high |
| B. Two-year average for all | Less sensitive to one year | Not possible for all: 9 of 14 utilities have no cash flow statement, and the asset schedule shows only one year of additions |
| C. Two-year average only where possible | Uses more data | Two different methods in one ranking |

**If A:** one row in `data/extracted/corrections.csv` and one line in the limitations. Note: for loss years the 90% tau default is applied, but it has no effect here because the model shows no profit to pay out.

## D3. Should EEV Energie-Ems-Vechte (r37) be in the stress test?

**Problem.** EEV is not a Stadtwerk in the everyday sense. It owns one gas transport pipeline, has no employees, and belongs to two Stadtwerke (PDF pp. 1, 5-6). It invested EUR 8 thousand in 2025, and the annual report has no asset schedule, so `capex_ppe` is missing and the checks stop it.

**Argument.** The model multiplies today's investment. 2x of EUR 8 thousand is still nothing, so the result would be "no breach", which says nothing about the energy transition. The rule says "replace by the first reserve", but this cluster (small wealthy) has no reserve.

| Option | Pros | Cons |
|---|---|---|
| **A. Keep in the gold set, leave out of the stress results, log as a failed observation (recommended)** | Honest; follows the missing-core-field rule; no empty result in the heatmap | 13 utilities with results instead of 14; small wealthy cluster has 1 member (Velten) |
| B. Enter EUR 8 thousand by hand and run it | 14 utilities | A meaningless "safe" result that lifts the peer median; also runs into D9 |
| C. Screen ranks 61+ for a replacement | Cluster filled | Breaks your 5 Dec decision to stop at rank 60; no time |

## D4. The 10 disagreements and this afternoon's label edits

**Problem 1: the labels, not the AI, seem to be wrong in most cases.** Claude's reading of the PDFs (please confirm each one yourself; `data/gold/adjudication.csv` is still empty on purpose):

| Utility | Field | Your label | Both AI models | What the PDF shows |
|---|---|---|---|---|
| r02 | interest_expense | 384.526,82 | 1.022.882,65 | p. 4 is the single company; the group P&L is p. 7 -> label slip |
| r02 | h_bank_debt_maturity | not found | 46.934.640,30 | Table of liabilities by term is on p. 12 -> label slip |
| r02 | owner_equity_injection | not found | 0,00 | p. 19 prints 0,00 -> both mean "nothing" |
| r02 | has_profit_transfer_agreement | n | y | Agreement exists, but with its own subsidiary (p. 41) -> question is unclear |
| r05 | entity_type | single | group | p. 1 says Konzernabschluss -> label slip |
| r05 | capex_ppe | -2.202 | -30.347 | p. 19: 30.347 is Sachanlagen -> two labels swapped |
| r05 | capex_intangible | -30.347 | -2.202 | Same swap |
| r05 | net_profit | ...165,03 | ...166,03 | p. 4: line 17 vs line 15, EUR 1 apart; our rule asks for line 15 |
| r05 | has_profit_transfer_agreement | y | n / empty | No such contract found by text search -> check |
| r37 | entity_type | group | single | p. 1: annual accounts of one company -> label slip |

**Problem 2: the labels changed after the 15:18 commit.** Between 15:18 and the scoring at 16:08, 4 scored labels changed in substance (interest for r02 and r05, entity type and equity injection for r05), and 2 went to "unsure" (r02 planned capex, r37 bank debt). The AI outputs were saved from 15:52. The files cannot show whether you edited before or after seeing them. For the interest and injection edits, the same rules were already in prompt v2.1 (14:56), which suggests a planned correction. With the committed labels the score is 81.5% (critical fields 80.6%); with the edited labels 84.4% (86.7%). Both models tie either way.

**Problem 3: one error that agreement hides.** For Ettlingen's net profit, your label and both models say -494.653,79. Our rule (whole group, incl. minority share) gives -528.938,24 (p. 19). The effect is small (0.2 pp in 2035), but it shows that agreement with the gold set does not prove a value is right.

| Option | Pros | Cons |
|---|---|---|
| **A. Check all 10 in the PDF, fill in adjudication.csv, rescore, report both rounds, and log the afternoon edits (recommended)** | Strong AI-workflow story: "the AI comparison found errors in my own hand labels"; fully transparent | About 30 minutes; the final score will look very high on only 3 reports, so say that it is optimistic |
| B. Report only 84.4% | No work | Understates the AI; leaves known label errors in the gold set |
| C. Report only the corrected score | Looks best | Looks like labels were fitted to the AI |

## D5. Which 2 utilities to hand-check outside the gold set?

**Problem.** 9 of 14 utilities have no cash flow statement, so their capex comes from the asset schedule (`h_additions_ppe`). **The gold set never scored that field** (the cells were left blank, and EEV has no schedule). So we have no accuracy figure for the route most of the sample uses.

| Option | Pros | Cons |
|---|---|---|
| **A. First two by rank where the page finder found no cash flow page: Ribnitz-Damgarten (r08), Lehrte (r11) (recommended)** | Tests the untested route; a rule, not a favourite; Lehrte's report also mentions profit transfer agreements | 2 small checks, still not a full accuracy figure |
| B. Two random utilities | Pure random | May pick two easy reports with cash flow statements |
| C. Four utilities | Stronger | About 1 hour more |

Check at least: `h_additions_ppe`, `h_additions_intangible`, `depreciation`, `interest_expense`, `net_profit`, `h_profit_transferred`, `h_appropriation`. Label from the PDF **before** opening the AI output.

## D6. Measure prompt v2 against v2.1?

**Problem.** The report outline promises "accuracy before / after" for the prompt. But only v2.1 was run on the gold set. There is no "before" number.

| Option | Pros | Cons |
|---|---|---|
| **A. Run the old v2 (git commit b7ae537) with Haiku on the 3 gold reports (recommended)** | Real before/after evidence for "Iteration and verification" (10 points); about USD 0.03 and 3 minutes; "no difference" is also a valid result | Needs a small `--prompt` option in `extract_llm.py` so the new outputs are not overwritten |
| B. Skip it | No work | You can only describe the traps, not show that they helped |

Use the labels after D4.

## D7. Demo utility

**Problem.** Open since 4 Dec (Menden fell out of the sample). It blocks the 3-year hand calculation and the worked example.

| Option | Pros | Cons |
|---|---|---|
| **A. Neubrandenburg (r05) (recommended)** | All 8 automatic checks pass; has a cash flow statement and its own 2026 plan (EUR 56.4m = 1.73x); the transfer decision decides between "safe" and "breach", which is the city's question | Depends on D1; very large Sonderposten, so the equity definition moves the 2035 ratio by 17 pp |
| B. Ettlingen (r02) | Clear early breach | Loss year and high capex (D2) make it a hard case to explain first |
| C. Pick one of the other ready utilities, e.g. Lehrte or Halberstadt | Profit transfer agreement, early breach | Capex comes from the asset schedule, the route we have not hand-checked yet (D5) |

## D8. Which backtest?

**Problem.** The plan says: download older reports (FY 2021) for 2-3 utilities. The code does another one: start from the prior-year column, predict the base year. After the full run, the built version works for **only 2 utilities**, because it also asks for last year's capex, which the asset schedule does not show.

**Argument.** Last year's capex is not needed to predict one year: the code feeds in the actual capex, and extra depreciation starts only in year 2. Without this requirement the dry run works for 8 utilities: errors from -2.9 to +6.5 pp, on average 2.1 pp (absolute). The largest error is Velten.

| Option | Pros | Cons |
|---|---|---|
| **A. Built backtest, without the prior-year capex requirement (recommended)** | 8 utilities instead of 2; no downloads; about 15 minutes of code and test | Tests one year only, not a path to 2035 |
| B. Built backtest as it is | No work | 2 utilities (-0.5 pp Ettlingen, -2.2 pp Neubrandenburg) |
| C. Older reports | Tests several years | About 1.5 to 2 hours incl. captcha downloads and extraction |

## D9. The model can produce an equity ratio above 100% (Velten)

**Problem.** In the dry run Stadtwerke Velten (r50) reaches an equity ratio of **127.6% in 2035. That is impossible.**

**Why.** Velten has no bank debt and invests less than it writes off. The model uses spare money to repay debt, and when there is no debt left it keeps going: "negative debt" of about EUR 18m. In reality this money would sit in the bank account and total assets would grow. The tests did not catch it, because the balance sheet still adds up with negative debt.

**Argument.** One impossible number on the dashboard damages trust in all the others. In the dry run only Velten is affected.

| Option | Pros | Cons |
|---|---|---|
| **A. Bank debt cannot fall below zero; spare money stays in the company as cash (recommended)** | Correct accounting; Velten becomes about 89%; good AI-workflow example (tests passed, result impossible) | Changes Eq. (13), (16) and (17) in the spec, `stress_model.py` and one new test; about 30 minutes |
| B. Show "above 75%, no risk" and no path for such utilities | Fast | Hides a known error in the model |
| C. Leave Velten out | Fastest | Drops a valid utility; with D3 the small wealthy cluster would be empty |

**If A:** decide whether spare cash earns interest. Suggestion: 0% (cautious, simple).

## References

No external sources. Figures come from the annual reports in `data/sampling/checklist/` (r02, r05, r15, r37; PDF pages as given, which equal the printed "Seite n von m") and from the scripts in `code/`.
