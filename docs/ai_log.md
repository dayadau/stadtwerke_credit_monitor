# AI workflow log
*This has been created and mainted by AI. The idea of the AI_log document is to documenting major prompt and co-working between Daya and AI.*

## 2026-11-30 – Find latest annual reports for 5 Stadtwerke
- **Tool:** Claude (Opus 5.5) + web search
- **Prompt:** "Use stadtwerke-report-check on Stadtwerke Koeln, Augsburg, Mannheim (MVV), Osnabrueck and a small one, for the latest year" (skill instructions in the skill file)
- **Output:** report links in `data/sources.csv`
- **Check:** opened each result; checked fiscal year and company on cover/notice
- **Error:** Koeln 2025 full report not online (public notice only); Augsburg Holding 2025 report not found (only subsidiary swa Netze)
- **Fix:** Koeln → 2024 report as fallback; Augsburg → manual Unternehmensregister download

## 2026-11-30 – Extract 7 fields with page numbers
- **Tool:** Claude + web page reader (a small model summarises the PDF text)
- **Prompt:** `prompts/extract_v1.txt`
- **Output:** `data/clean/feasibility_extraction.csv` (4 utilities)
- **Check:** (1) Bilanzsumme equal on Aktiva and Passiva side; (2) computed equity ratio vs. ratio stated in the Lagebericht (`code/feasibility_checks.py`)
- **Error:** Osnabrueck, Osterholz, Koeln match within 0.03 pp. MVV: 39.4% computed vs 44.1% stated (stated one is an "adjusted" ratio). Reader truncated long PDFs (Osnabrueck Prognosebericht, Koeln balance sheet page). Some total rows have no label (MVV, Osterholz equity). Koeln 2024 net profit: report 299.7 vs press 299.8 Mio EUR.
- **Fix:** MVV flagged as different definition; truncated/unlabelled values marked "partial"; hand check planned

## 2026-11-30 – Framing: evidence for the customer problem
- **Tool:** Claude (Opus 5.5) + web search
- **Prompt:** "Is there research that actually reports this gap for the city/owner of Stadtwerke? Check and report the truth, no making up" – follow-up: "What proof that their budgets are under pressure? How soon, which paper?"
- **Output:** KfW/PwC (2025b, Fokus Volkswirtschaft Nr. 519), Agora Energiewende / Dezernat Zukunft / Stiftung Klimaneutralitaet (2026), Destatis press release Nr. 114 (Apr 2026), ZfK articles (illustration only)
- **Check:** compared claims in secondary sources with the primary documents
- **Error:** (1) Agora calls 31.9 bn € the "core budget" deficit; Destatis: 31.9 bn € = core + extra budgets, core alone 29.4 bn €. (2) PwC author interview: "80%" of the extra equity needed within 10 years; KfW document: 40 of 47 bn € ≈ 85%.
- **Fix:** cite Destatis for the deficit and the KfW document for the timing

## 2026-11-30 – Framing: gap claim
- **Tool:** Claude (Opus 5.5)
- **Prompt:** – (claim in the first plan and README: existing studies "only give sector totals")
- **Output:** project framing
- **Check:** read the KfW/PwC method description
- **Error:** the study models 5 utility clusters, not only sector totals; per-utility analyses exist privately (business plans, banks, auditors) → claim was overstated
- **Fix:** claim narrowed to "no public, comparable, per-utility view"; README and plan updated

## 2026-11-30 – Method review: retained-profit assumption
- **Tool:** Claude (Opus 5.5)
- **Prompt:** "How many scenarios should the stress test have?" (after reading the KfW finding on profit transfers)
- **Output:** 3 × 2 scenario grid (capex level × profit policy)
- **Check:** compared the stress-test assumption with the KfW/PwC finding that cities can hardly give up profit transfers
- **Error:** the plan assumed equity grows by retained profit – too optimistic where the city takes the profit
- **Fix:** added the profit-policy dimension (transfer continues / full retention); new must-have fields: profit before transfer, transfer to the city

## 2026-12-01 – Feasibility Check
- **Tool:** Did not use AI
- **Description:** Conducting the hand-check on data extraction from the feasibility_extract skill setting up earlier with Claude Opus 5.5. The goal is to assess whether public data availability is there to support the building.  
- **Output:** Feasibility table of correct probability
- **Decision:** conditional GO (confirmed 9 Dec): core fields reported in 4 of 5 reports, but strictly found in every field for only 1 of 5, so GO with a hand check of the extraction as the condition

## 2026-12-02 – Sampling Rules
- **Tool:** Claude Opus 5.5
- **Prompt:** [Presenting three different ways can classify Stadtwerke for the sample group]
- **Output:** Claude suggest the cut-offs based on Stadtwerke's revenue which is €200 million and €1 billion is citing without sources. After cross-check the correct benchmark for 
classification is €50 millino to €500 million

## 2026-12-02 – Sampling Capability
- **Tool:** Claude Opus 5.5
- **Prompt:** Describing the criteria of the sampling tool needed (keyword_extraction, sampling_rules, randomisation size) and suggesting what can be the best approach to randomise data
- **Output:** Claude build the output which is sample_stadtwerke python tool to randomise 40-50 Stadtwerke. He/she divide the capibilities into 1) draw and 2) select. Which from the drawed sample, select the one fits which the requirements of diversifying in Stadtwerke classification. 

## 2026-12-03 – Screening of the 45 sampling candidates (stadtwerke-report-check skill)
- **Tool:** Claude (Opus 5.5), web search + reading PDFs online; skill stadtwerke-report-check
- **Prompt:** "Use the skill /stadtwerke-report-check to fill candidates_worksheet.csv with the most recent year; return a sources CSV like data/sources.csv"
- **Output:** data/sampling/candidates_worksheet_filled.csv (45 rows), data/sources_sampling.csv (33 sources). Original worksheet left unchanged.
- **Check:** equity ratio recomputed from Bilanzsumme and Eigenkapital and compared with the stated ratio; Aktiva = Passiva checked where the balance sheet was readable; dry run of `select` on the filled file (temp folder) -> 3 sample, 1 incomplete, 40 ineligible.
- **Errors found:** (1) Esslingen Bekanntgabe 2024 prints Aktiva 250.970.129,10 but the parts add up to 239.970.129,10 = Passiva (typo in source). (2) Menden and Neubrandenburg state only a "wirtschaftliche" EKQ (incl. Sonderposten), 3–28 pp above the balance-sheet ratio. (3) Unna names two different 24% shareholders (Westenergie vs RWEP). (4) Gunzenhausen and Rhoengas websites show Bilanzsumme without a clear year -> not used. (5) Several values only available from secondary sites (handelsregister.ai, fusionbase) -> kept in notes, not in the data columns.
- **Fix:** worksheet uses only primary sources (company/city documents); secondary values and open questions marked "CHECK" in the note column. Bundesanzeiger could not be read automatically (per-page approval/captcha), so most small utilities still need a manual download.
- **Open decision (Daya):** does "report online" include the Bundesanzeiger/Unternehmensregister? If not, 25+ small/medium candidates drop out and the sample is biased toward utilities that publish their own Geschaeftsbericht.
- **TODO:** hand-check at least 2 rows against the PDF (suggest Unna and Menden).

## 2026-12-03 – Extraction from the 34 downloaded register PDFs (data/sampling/checklist)
- **Task:** read Bilanzsumme, bilanzielles Eigenkapital, fiscal year, accounts level, owners and Kapitalflussrechnung from 34 PDFs; update candidates_worksheet.csv in place.
- **Model:** Claude Opus 5.5 (pdftotext + small Python search scripts, values read line by line).
- **What came out:** 31 rows filled with exact EUR figures and a double_check column; 2 wrong PDFs and 1 wrong entity found.
- **How it was checked:** Aktiva = Passiva; equity ratio recomputed and compared with the ratio stated in the Lagebericht (matched within 0.1 pp in 21 reports); where no ratio was stated, a second figure from the Lagebericht was used (e.g. SVS: Verbindlichkeiten = 43,3% of Bilanzsumme).
- **Errors found:** (1) The search script picked a segment balance sheet (Taetigkeitsabschluss Elektrizitaetsverteilung, 7,1m) for Kirchzarten instead of the company balance (18,7m); caught because the stated EKQ of 33% did not match 21.6%. Same trap existed for Gunzenhausen, Hollfeld and Gemuenden (segment balances in the same PDF). (2) Waldkirch: earlier web screening said "majority public owner = y", but the Anhang names Alb-Elektrizitaetswerk Geislingen-Steige eG (a cooperative) as the sole shareholder -> now ineligible. (3) Zehdenick: the downloaded JA is Stadtwerke Zehdenick (water/heat), which only manages Gasversorgung Zehdenick, a separate company -> figures not used. (4) r17 and r41 are PDFs of other companies (Eichsfelder Buerotechnik, Erdgas Plauen). (5) Ettlingen PDF holds both Einzel and Konzern balance sheets; first pass took the Einzel one (95,2m) -> switched to Konzern (134,3m) under the Konzern-first rule. (6) Buchen and Bad Nauheim: old worksheet values were prior-year figures.
- **Fix:** company balance used only when the EKQ cross-check matched; wrong files/entities have empty figures so select cannot sample them; all open points in double_check.
- **Follow-up (by hand, during the screening of 4-5 Dec):** re-download r04 (Gasversorgung Zehdenick), r17, r41; save the 3 blocked PDFs (enercity, Unna, Menden); fill municipalities_served for the 50-500m rows; hand-check 2 rows (suggest Kirchzarten and Ettlingen).

## 2026-12-04 – Review of the stress model (`code/stress_model.py`) against the model_spec
- **Tool:** Claude (Opus 5.5). Code review + a second, independent implementation in the cloud workspace (Python).
- **Prompt (review, 4 Dec):** "Give me the model spec ... with what has been drafted in stress_model.py" – the review happened while turning the code back into written rules.
- **Output:** (1) read the code line by line against `docs/project_plan.md` and our KfW/PwC notes (`docs/idea_critical.md`); (2) wrote a second implementation from the spec text only, switched the new rules off, and compared it year by year with the old code on Osnabrueck (test T4).
- **Error – the code had changed the plan without saying so (3 silent drifts):**
  1. *Profit lever.* Plan: test "transfer to the city continues vs. full retention". Code: transfer share fixed at 0; only "city injects EUR 15m/yr vs. nothing" was tested. For any utility that pays out profit, the main lever was never tested. Not visible for Osnabrueck (it pays nothing), which is why it went unnoticed.
  2. *Breach year.* Plan: record the year the equity ratio falls **below** 25%. Code: recorded the first year it is **at or above** 25% (`first_year_at_or_above_25`). Osnabrueck starts at 23%, so the output answered a different question than the one asked.
  3. *Grant release.* Plan/PwC (long version p. 18, p. 20): grants are released into profit over the asset life. Code: grants were added to the Sonderposten but never released, so profit was slightly too low and the model did not match the source it follows.
- **Second check result:** with the new rules switched off, the independent implementation and the old code give the same path (difference 0.0). This shows the arithmetic and timing are consistent. It does **not** show the assumptions are right, because both versions could share the same wrong assumption. That part is covered by the backtest, the KfW benchmark and the sensitivity analysis.
- **Fix:** all three written into the spec as explicit decisions (decisions.md, 4 Dec): both profit levers with a transfer rule (data first, else 90% default); breach logic for the 25% and 20% lines, including "already below -> recovery year"; grant release the PwC way.
- **Lesson for the workflow:** write the spec first, then let AI write code from it, then check with tests that do not depend on the code (an independent re-implementation + hand case T3). Without a written spec, there was nothing to compare the AI's code against, so the drift stayed hidden.

## 2026-12-04 – Model spec v1 -> v2: logic error found by a sensitivity check
- **Tool:** Claude (Opus 5.5); independent reference implementation in Python (cloud workspace).
- **Prompt:** Daya giving input from the StromNEV life time finding from the StromNEV Anlage 1. Asking AI to updating the model_spec"
- **Output:** proposal to raise the useful life from 30 to 35 years; while testing it, the error below.
- **Check:** ran the central case with L = 20 / 35 / 45 years.
- **Error:** in v1 a *longer* useful life gave a *lower* equity ratio. Cause: profit was a return on assets *after* depreciation, and depreciation was then added back to get cash. So less depreciation meant less cash, while profit did not rise. An accounting choice changed the cash, which is wrong. v1 had passed its own tests (balance sheet adds up; old code reproduced exactly); those tests could not catch it.
- **Fix:** spec v2 builds profit from EBITDA: EBITDA_t = EBITDA0 + e x (growth in non-grant assets); profit = EBITDA - depreciation + grant release - interest. Depreciation now cancels out of cash. On the made-up test utility the ratio 2035 is 28.3% / 29.2% / 29.5% for L = 20 / 35 / 45 (v1: 27.1% / 25.8% / 25.4%). New test T5 checks the direction. 

## 2026-12-04 – Gold set built from an outdated file
- **Tool:** Claude (Opus 5.5)
- **Prompt:** "I confirm this change. Add the gold-set rule to the plan ..."
- **Output:** gold set of 6 utilities (incl. Hollfeld, Unna) and demo utility Menden.
- **Check:** Daya noticed that Hollfeld is out under the new Eigenbetrieb rule.
- **Error:** Claude applied the rule to a copy of `sample_final.csv` read earlier in the day; the file had been rewritten at 20:53 (13 utilities instead of 10). Unna and Menden were no longer sample members.
- **Fix:** rule re-applied to the current file (Ettlingen, Wuelfrath, ZVO, EEV, Neubrandenburg, Ribnitz-Damgarten); "no cash flow statements" observation corrected (5 of 13 have one). Lesson: re-read the source file right before building on it.

## 2026-12-04 – Source checks for the model spec
- **Tool:** Claude (Opus 5.5) + web search, Bundesbank API (built-in browser)
- **Prompt:** Daya's review and find the right Bundesbank series needed; find the Agora 2025 and Grant Thornton 2025 sources.
- **Output:** Bundesbank series BBIM1.M.DE.B.A2A.P.R.1.2240.EUR.N (values to Oct 2026); PwC 2017 benchmark as second payout source; Agora et al. (2025) publication page; Weichel & Welling (2025) for the 30% Querverbund tax effect.
- **Check:** compared each figure with the source text; checked the running page headers of the PwC long version.
- **Error:** (1) earlier interest figure (3.8%) was a euro-area series, not Germany; (2) the data dictionary cited PwC p. 19 / p. 23, but the printed pages are 18 / 22; (3) one cited article (ZfK on BET) is paywalled; (4) the spec cited "Grant Thornton (2025)" without author or title.
- **Fix:** German series used (3.95%); pages corrected; ZfK source replaced; full APA references with links in every document.

## 2026-12-06 – Extraction tools built while labelling
- **Tool:** Claude (Opus 5.5)
- **Prompt:** "Now I will handlabel gold set and I have 30 minutes - my credit usage will be reset, any task of today I can run in the mean time to not waste the credit"
- **Output:** `fields.py`, gold template, `extract_llm.py`, `score_extraction.py`, business model draft
- **Check:** scoring script tested on fake data with 9 planted errors; all 9 sorted correctly. Scoring rules written before any model output existed
- **Error:** for fields with several items the table showed only the first one
- **Fix:** all items shown

## 2026-12-06 – Prompt v2 -> v2.1 (traps from hand-labelling)
- **Tool:** Claude (Opus 5.5) + Daya's hand labels
- **Prompt:** "So help me 1. Add decision to deciison.md about freeze the gold set 2. Adding the traps to prompt v2 [...]"
- **Output:** traps T1-T6 and the key `unit_prior`
- **Check:** each trap comes from a real report, e.g. EEV prints the current year in € and the prior year in T€
- **Error:** v2 itself was never run on the gold set, so there is no "before" accuracy
- **Fix:** v2 run and scored on 7 Dec (entry "Old prompt v2 vs v2.1" below)

## 2026-12-06 – Model comparison on the gold set (round 1)
- **Tool:** Claude Haiku 5.5 and Claude Sonnet 5.5 via OpenRouter, prompt v2.1, temperature 0; Nemotron 3 Ultra (free) gave no output
- **Prompt:** `prompts/extract_v2.txt` (v2.1, hash 8d5eae6b8a8f)
- **Output:** 3 reports per model; cost USD 0.03 (Haiku) and 0.46 (Sonnet)
- **Check:** scored against the hand labels: both 84.4% of 64 fields, 86.7% of 30 model-critical fields, 100% of units correct, the same 10 disagreements
- **Error:** in most of the 10 cases the hand label seems wrong, not the AI: single-company page instead of group page, two capex lines swapped, "single" for a group report (confirmed by hand in the PDF on 7 Dec: 7 of 10)
- **Fix:** scores frozen before any change (`round1_before_adjudication/`); PDF check done 7 Dec (`data/gold/adjudication.csv`, round 2 below)
- **Limits:** 3 reports, the same ones the prompt was tuned on; some labels were edited after the 15:18 commit, before the AI outputs were opened (decisions.md, observations 6 Dec and confirmations 9 Dec)

## 2026-12-06 – Same accuracy, opposite result (consistency check)
- **Tool:** Claude (Opus 5.5), dry run in a scratch copy
- **Prompt:** "Do consistency check of all other files [...] If there is anything you need to change that affect the core of the project [...] Give me a list of decision I need to make"
- **Output:** both models' extractions pushed through the stress model
- **Check:** compared the headline per utility between the two models
- **Error:** Neubrandenburg falls below 25% in 2031 with Haiku's output and not at all with Sonnet's. Haiku filled a prior-year slot (EUR 3.825m dividend) that Sonnet left empty. The code divided it by the wrong year's profit, so the city's share became 50% instead of 0%. The field was not in the hand labels, so the accuracy score could not see it
- **Fix:** done 7 Dec (D1): the share uses only the latest year. Check: both models' outputs now give 0% and a 2035 ratio of 32.8%
- **Lesson:** test AI extraction on the final result, not only field by field. A small difference in a sensitive input can matter more than ten harmless ones.

## 2026-12-06 – Full extraction run on 14 utilities
- **Tool:** Claude Haiku 5.5 via OpenRouter, prompt v2.1; Daya run on VS Code terminal
- **Prompt:** `prompts/extract_v2.txt`
- **Output:** 14 JSON files, USD 0.14 in total
- **Check:** `check_inputs.py`: 8 of 14 utilities ready for the model, 6 blocked
- **Error:** (1) Gunzenhausen prints its loss without a minus ("Jahresfehlbetrag 740.356,87"); copied as printed it became a profit. (2) Speyer: answer cut off at 16,000 tokens. (3) Kleve: the page finder (code, not AI) missed the company's asset schedule. The AI refused to use the grid-segment tables instead and said so in its note
- **Fix:** done 7 Dec: values read in the PDF and entered in `data/extracted/corrections.csv`, r14 rerun without the answer limit; 13 of 14 utilities ready (EEV out by D3). (1) was caught by the equity roll-forward check: equity fell by exactly EUR 740,356.87
- **Lesson:** "copy exactly as printed" keeps numbers traceable, but signs then need a check that uses the meaning, not only the text.

## 2026-12-06 – Checking the result from stress model
- **Tool:** Claude (Opus 5.5), dry run on all 14 utilities
- **Prompt:** do the consistency ceck
- **Output:** read every headline for plausibility
- **Error:** Velten reaches an equity ratio of 127.6%. The AI-written model turns spare money into negative debt once all debt is repaid. All 15 tests pass, because the balance sheet still adds up
- **Fix:** done 7 Dec (D9): debt cannot go below zero, the rest is cash, interest expense cannot go below zero. Velten 2035: 88.0%. New test T7. While fixing it, Claude found that the full-retention runs of r12 had the same error
- **Lesson:** tests written together with the code share its blind spots. Unusual real data (a company without debt) found what the made-up utility could not.

## 2026-12-07 – Model comparison on the gold set: round 1 vs round 2
- **Tool:** `code/score_extraction.py`; PDF check by Daya, label entry by Claude (Opus 5.5)
- **Prompt:** no new extraction. The same AI answers of 6 Dec (prompt v2.1) were scored twice; only the hand labels changed
- **Output:**

| | Haiku 5.5, round 1 | Haiku 5.5, round 2 | Sonnet 5.5, round 1 | Sonnet 5.5, round 2 |
|---|---|---|---|---|
| All fields correct | 84.4% (54 of 64) | **98.4% (63 of 64)** | 84.4% (54 of 64) | **96.9% (62 of 64)** |
| Model-critical fields correct | 86.7% (26 of 30) | **96.7% (29 of 30)** | 86.7% (26 of 30) | **96.7% (29 of 30)** |
| Correct page | 90.3% | 93.9% | 90.3% | 93.9% |
| Correct unit | 100% | 100% | 100% | 100% |
| Cost for the 3 gold reports | USD 0.03 | same run | USD 0.46 | same run |

- **Check:** all 10 disagreements looked up in the PDFs (`data/gold/adjudication.csv`): 7 errors in the hand labels, 3 where both answers are acceptable, 0 clear AI reading errors. 9 labels corrected (list in `docs/decisions.md`, 7 Dec)
- **Error:** still counted as wrong in round 2: r05 `net_profit` (both models; EUR 1 apart, both numbers are printed and the rule does not say which line to take) and r05 `has_profit_transfer_agreement` (Sonnet left it empty). Missed by the comparison: r02 `net_profit`, where the label and both models took the line after the minority share (-494.653,79 instead of -528.938,24)
- **Fix:** labels corrected, both rounds reported. r05 `net_profit` label kept, so it was not changed to match the AI. r02 `net_profit` not changed
- **Limits:** round 2 is optimistic. Only 3 reports, the same ones the prompt was tuned on, and only the disagreements were rechecked. The new `summary.md` shows USD 0.14 for Haiku; that is the cost of all 14 reports
- **Lesson:** a disagreement can be a human error, and agreement between a person and two AI models does not prove that a number is right.

## 2026-12-07 – Hand check of 2 utilities outside the gold set (D5)
- **Tool:** `code/score_handcheck.py`; AI values from Claude Haiku 5.5 (prompt v2.1, run of 6 Dec); labels by Daya from the PDFs
- **Prompt:** no new extraction
- **Output:** 17 fields for Ribnitz-Damgarten (r08) and Lehrte (r11), in `results/extraction/handcheck_outside_gold.csv`

| | Correct |
|---|---|
| First comparison | 15 of 17 |
| After correcting one hand label | **16 of 17** |
| Capex from the asset schedule (4 of the 17 fields) | 4 of 4, both times |

- **Check:** both mismatches looked up in the PDFs
- **Error:** (1) Human: r11 `depreciation` was labelled 964.655,66 from the accounts of one activity (p. 19). The whole company is 3.286.890,49 (p. 8), as the AI had it; the asset schedule gives the same total (187.677,30 + 3.099.213,19). (2) AI: r08 `h_retention_quote` is "y", based on a sentence about the 2024 profit (p. 11). The figure in the quote is right, but our rule uses only the latest year (D1), so the answer is "n"
- **Fix:** (1) label corrected. (2) counted as an AI error. Cause: the prompt did not say which year this field means. No effect on the stress test, because the printed payout (TEUR 460) is used first
- **Limits:** only 2 reports. Claude explained fields and pointed to values while Daya labelled (most of r11, part of r08), so not all labels are independent. The r08 values for capex, depreciation, interest and profit (5 fields) are Daya's own, and all match. r08 `h_appropriation` matches partly by luck: the label is the 2025 proposal (p. 13), the AI took the 2024 payout (p. 11), and both are TEUR 460
- **Lesson:** an AI can copy a number correctly and still answer the wrong question. If a rule depends on the year, the prompt must say so.

## 2026-12-07 – Why 6 of 14 utilities were not ready
- **Tool:** `code/check_inputs.py`; causes traced by Claude (Opus 5.5) in the page lists, run log and AI notes

| Utility | What stopped it | Cause | Fix |
|---|---|---|---|
| Gunzenhausen (r15) | Interest and capex missing | **Page finder:** took the P&L pages of single activities (pp. 15-18, 20), not pp. 9-10. **Report:** no asset schedule in the PDF | 4 values read in the PDF by Daya |
| Kleve (r16) | Capex missing | **Page finder:** took the asset schedules of single activities, not the company's (p. 20) | 2 values read in the PDF by Daya |
| Speyer (r14) | Capex missing | **Our setting:** answer cut off at 16,000 tokens | Limit removed, rerun complete |
| Ettlingen (r02) | Unit flag on a 0,00 | **Report:** header says T€, figures are in € | Accepted by Daya |
| Ribnitz-Damgarten (r08) | Unit flag on a 0,00 | **Report:** no unit printed in the table (p. 11) | Accepted by Daya |
| EEV (r37) | Capex missing | **Report:** no asset schedule | Left out of the stress test (D3) |

- **Result:** none of the 6 stops came from the AI misreading a number
- **Error the stop rule did not cover:** Gunzenhausen's loss was read as a profit. This raised only a "review" flag, which does not block the model. The utility was stopped by the missing fields, not by the wrong sign
- **Check of the 6 new values:** Claude named page and line, Daya typed the numbers from the PDF. All 6 match Claude's proposal. Twice Daya first read a wrong line (r15: net financial result instead of interest; r16: depreciation instead of additions). The wrong numbers were noticed because they did not match the proposal, and sums in the report showed what they were
- **Lesson:** read the AI's notes before changing the prompt. For r15 and r16 they said which pages were missing

## 2026-12-07 – Scripts pointed to old files
- **Tool:** Claude (Opus 5.5), rerun of the pipeline in a scratch copy
- **Prompt:** "Check that I ran the pipeline in my folder"
- **Error:** (1) Claude ran `derive_fields.py` without `--raw`. The default was still the folder of 5 Dec, so the script read one old test file (r02, prompt v2). In that file Ettlingen's loss is EUR -528.9 million instead of about -0.5 million (euros read as thousands). (2) Found while fixing this: `sample_stadtwerke.py draw`, the first command in the README, replaced the final hand-checked worksheet with an empty one
- **Check:** `check_inputs.py` stopped r02 ("larger than total assets - unit error?") and the model wrote 0 utilities. Claude first missed this message and only saw that the files differed from Daya's
- **Fix:** current paths now stand in one file, `config/current_files.json`; the scripts read it and print the path they use. `draw` writes to `candidates_worksheet_new_draw.csv`. Rerun without options: inputs, check status and result tables identical to Daya's run; 17 tests pass. Daya's results were never affected
- **Rejected:** "always take the newest file". The D6 test will write a newer folder with the old prompt v2, and the model would then use it
- **Lesson:** a default can go out of date without an error message. A check that blocks bad data is worth more than one that only warns

## 2026-12-07 – Excel hand check of the stress model (Neubrandenburg, r05)
- **Tool:** Excel (Daya); sheet, formulas for the 16 steps and `code/compare_handcheck.py` by Claude (Opus 5.5)
- **Output:** `results/handcheck_r05.xlsx` by Daya, years 2026 to 2028
- **Check:** Daya ran the comparison herself: **54 of 54 ok, Excel = code for 3 years** (16 steps, equity ratio and balance check per year; tolerance 1 euro)
- **Timing:** extra depreciation, release of new grants and interest on new debt all start in 2027, one year after the investment, as model_spec 5.1 says

## 2026-12-07 – Old prompt v2 vs v2.1 (D6)
- **Tool:** Claude Haiku 5.5 through OpenRouter, `code/score_extraction.py`; both run by Daya. Difference between the answers traced by Claude (Opus 5.5)
- **Prompt:** `prompts/extract_v2_0.txt` (v2, 5 Dec) against `prompts/extract_v2.txt` (v2.1, 6 Dec: known traps T1-T6 and `unit_prior`)
- **Output:** **v2: 98.4%, v2.1: 98.4% (63 of 64 each). No difference in the main score**

| Haiku 5.5 | v2 | v2.1 |
|---|---|---|
| All fields (current year) | 98.4% (63 of 64) | 98.4% (63 of 64) |
| Model-critical fields | 96.7% (29 of 30) | 96.7% (29 of 30) |
| Prior-year value | **72.7% (24 of 33)** | **97.0% (32 of 33)** |
| Cost for the 3 gold reports | USD 0.03 | USD 0.03 |

- **Check:** the main score does not count the prior-year value, so the answers were compared field by field
- **Error (v2):** EEV (r37) prints the current year in EUR and the prior year in TEUR. v2 has no place for a second unit, so 8 scored prior-year values came out 1,000 times too small. The 9th miss is the known EUR 1 case in r05 `net_profit`, in both versions
- **Fix:** `unit_prior` in v2.1 solved all 8. The known traps T1-T6 changed no scored value: Haiku did not fall into them with v2 either
- **Limits:** one run per prompt and 3 reports, the same ones v2.1 was written from; labels were corrected after looking at the v2.1 answers; all 8 differences come from one report, which is not in the stress test. Prior-year values are used for the check on unusual base years and the backtest
- **Lesson:** a headline score can hide the difference. Look at what it does not measure

## 2026-12-08 – Second AI reviews the dashboard (v2 -> v3)
- **Tool:** Claude Sonnet 5.5 as reviewer, in a separate chat outside the project (no project history); Claude (Opus 5.5) for checking and fixing
- **Prompt:** "give me aprompt so I ask another Ai to give feedback on the dashboard indepdentdently"; full review prompt in `docs/dashboard_review.md`, section 5
- **Output:** 16 points (`Dashboard_review_fix_list.pdf`)
- **Check:** every estimate recalculated with the stress model; Kleve's balance sheet read in the PDF; the rule on profit transfer contracts checked in the law (KStG, section 14)
- **Error (found by the second AI, confirmed):** (1) Kleve: the headline said "keep all profit" (EUR 78.4m until 2035), although about 15% is enough. (2) ZVO: "EUR 35.8m per year" is only needed in the first year; every year would be about twice the real need. (3) The 15% assumes that profit doubles; with flat profit it is 24%. (4) Kleve: EUR 6.8m of grants stand under another balance sheet line and were not counted
- **Error (of the second AI):** it wanted a "?" for all 4 utilities with an unusual base year. The model shows that the answer changes for only 2 of them (Speyer, Gunzenhausen). It also put the cost of keeping profit at EUR 12m; the model gives 9.8m
- **Fix:** `dashboard_v3.html`; new numbers come from `code/dashboard_extras.py`, the official model results are unchanged. 11 points accepted, 4 in part, 1 left as a known data gap (Kleve grants, Daya, 9 Dec)
- **Rejected:** "freeze the payment to the city" as a new action, because it only works if profit grows, which is the weakest assumption
- **Limits:** the reviewer saw screenshots only and is from the same model family as the builder. Claude built the dashboard and also judged the criticism. No real city treasurer has tested it
- **Lesson:** all numbers in v2 matched the model, so number checks could not find these problems. A reader with a role and a question could. But the reviewer was also wrong, so its points need a check too.