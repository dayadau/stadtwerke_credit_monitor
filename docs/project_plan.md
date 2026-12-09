# Stadtwerke Credit Monitor – plan (updated Sun 6 Dec 2026, evening)
*This has been created by AI and reviewed by Daya. This document is the base for the project management artifact created by AI and maintained by Daya, raw version of the this artifact can be found in /archive/project management_Credit Monitor Plan.html*

> **Note on paths (8 Dec 2026, late evening):** the folders were reorganised. This file keeps the paths that were valid when each entry was written. New places: `README.md`, section "Old and new paths".

- Deadline: **Thu 10 Dec 2026, 12:00 noon.**
- Own target: **submit by Wed 9 Dec, 23:59** (keeps the morning of the 10th as a safety buffer).
- Time budget (rule for planning is always take the time budget every day deduct by one hour since that is compensation for potential overplanning)

| Day | Goals | Hours |
|---|---|---|
| **05/12** | Finish all data preparation, model code and the sketch of dashboard ready for running the results | 7 |
| **06/12** | Comparing the extraction of AI prompt on gold set and test between two different cost AI models – **done** (3 of 6 gold reports) | 2 |
| **07/12** | Take the 9 open decisions (`archive/open_decisions_2026-12-06.md`) + full run stress model for sample and validation of the model with the based study from KfW | 5.5 |
| **08/12** | Backtesting the results + dashboarding the stress scenario + interpretation of the result in dashboarding | 6 |
| **09/12**      | Finish writing the report,  AI-workflow and clean up the repro for submission + fresh run the model based on the new repro for last run testing                   | 7  |



## Task tags – who does the work
| Tag | Meaning | Why it matters |
|---|---|---|
| **[BRAIN]** | Your own thinking: define, design, decide, interpret, hand-check | Earns the method, validation and reflection points |
| **[AI]** | You prompt Claude or an LLM and review what comes back (code, drafts, research) | Always followed by a check |
| **[AGENT]** | A skill or pipeline runs a batch job on its own (find reports, extract figures from many PDFs) | You set it up, then audit a sample |
| **✔** | Verification step | Goes straight into the AI-workflow section of the report |

Guiding rule: **AI reads and writes, code calculates, you decide.**

## Customer, value proposition, research question
- **Primary customer:** the city as owner of its Stadtwerk – in practice the *Beteiligungsmanagement* (the city office that manages its company holdings) and the *Kaemmerei* (city treasury).
- **Secondary users:** researchers and policy makers (open, comparable dataset).
- **Value proposition:** "For a city that owns a Stadtwerk: see – per utility and compared with peers – when its equity ratio would fall below 25% as investment rises, how much capital it would need, and what keeping vs. taking the profit transfer changes."
- **Research question:** Which Stadtwerke can fund their transition investments without falling below a 25% equity ratio, and how much does the city's profit transfer change that?
- **Gap (claim it precisely):** existing studies model 5 utility *clusters*, not individual utilities. Per-utility comparisons exist (DKB, BDO, business plans, banks, auditors), but not in public. **I found no public tool that shows single, named Stadtwerke side by side, looks ahead to 2035 and tests the city's own choice about the profit transfer** (narrowed 8 Dec, see `product_documentation.md`, section 2).

## Evidence base – the story behind the tool

This is half data product, half research. So the story only claims what the sources show.

1. **A wave of investment is coming.** To deliver the energy and heat transition, German energy utilities need to invest about EUR 535 bn up to 2045 in grids, heat networks and generation (Brilon & Brueggemann, 2025). Yearly investment is expected to rise from about EUR 14 bn in 2025 to a peak of about EUR 43 bn in 2033–34 (PwC, 2025, p. 2, p. 15).
2. **The utilities' own money is not enough.** The KfW/PwC study rolls five typical utilities forward year by year. Even after depreciation and public grants (20% of heat investment, 5% of grid investment), internal funds do not cover the investment (PwC, 2025, pp. 18, 20). The external gap is EUR 346 bn: EUR 47 bn equity and EUR 299 bn debt (Brilon & Brueggemann, 2025).
3. **Debt needs equity behind it.** Banks keep lending only while the balance sheet holds enough equity. Loan covenants (conditions in the loan contract) usually ask for about 20%; PwC adds a 5-point buffer and uses 25% (PwC, 2025, p. 22). So new debt must be matched by retained profit or fresh equity. About EUR 40 bn of equity is needed by 2035, around 85% of the total equity need (Brilon & Brueggemann, 2025), and the weakest group alone accounts for about 40% of it (PwC, 2025, p. 24). Utilities therefore have to watch their equity path years in advance, not when the bank asks.
4. **The owners are short of money too.** Most Stadtwerke belong to cities. German municipalities ran a record deficit of EUR 31.9 bn in 2025, the highest since 1990 (Destatis, 2026). Cities can hardly give up the profit transfers they receive (Brilon & Brueggemann, 2025). The equity gap is put at about EUR 68 bn (EUR 13 bn after other measures), and subordinated shareholder loans are proposed as one answer (Dezernat Zukunft et al., 2026). Cities and grant managers therefore need to know early how much capital each utility may need.
5. **What is missing.** The studies work with groups: five typical utilities (PwC, 2025, pp. 16–17) or seven clusters of 872 grid-operating utilities, with no public list of which utility sits in which cluster (Agora Energiewende et al., 2025, Abb. 10). A city cannot read off its own Stadtwerk there. DKB and BDO compare single utilities, but not in public. The Credit Monitor adds a public view of named utilities that looks ahead to 2035 and tests the city's choice about the profit transfer.

**What the evidence does not show (keep the claim small):**
- Customer need is **inferred** from studies and public statements. It was not tested in interviews with a Kaemmerei or Beteiligungsmanagement (no time, solo project). Name this in the report.
- The studies are scenarios, not forecasts. A fall below 25% is a signal that the city must act, not a default (model_spec.md section 12).

## Done – frozen record (30 Nov – 6 Dec)

| Date | [Tag] What | Result |
|---|---|---|
| Mon 30 Nov | [BRAIN] Framing: city as main customer; method before data; scenario design | Customer, research question and 3 × 2 scenarios + Querverbund counterfactual fixed |
| Mon 30 Nov | [AI] ✔ Source search, checked against primary sources | Destatis instead of Agora for the deficit; KfW 85% instead of an interview's "80%" |
| Mon 30 Nov | [AGENT] Feasibility run on 5 utilities (`stadtwerke-report-check`) | Conditional GO; MVV out (IFRS, adjusted ratio); planned capex never fully reported → capex scenarios |
| Wed 2 Dec | [BRAIN] Sampling rules fixed before the draw; [AI] sampling script | `config/` committed; draw with seed 20261202. AI-workflow examples: (a) Claude's first, unsourced size cut-offs (EUR 200m / 1bn) replaced by Agora's published thresholds (EUR 50m / 500m); (b) ✔ test on fake data: the draw is identical when input rows are shuffled |
| Thu 3 Dec | [AI] ✔ Screening of 45 candidates + 34 register PDFs | Errors caught by the equity-ratio cross-check (segment balance sheets, wrong entities) – ai_log.md |
| Fri 4 Dec | [BRAIN] Hand check of the worksheet; Eigenbetriebe excluded (after the draw – see sampling_method.md §6) | 13 utilities in `sample_final.csv`; 3 clusters short |
| Fri 4 Dec | [BRAIN] Gold-set rule fixed before labelling, then applied | Ettlingen (2), Neubrandenburg (5), Wuelfrath (6), Ribnitz-Damgarten (8), ZVO (31), EEV (37). Rule in decisions.md (4 Dec). 3 reports with a cash flow statement, 3 without, so both direct fields and fallbacks are tested |
| Fri 4 Dec | [BRAIN] Model spec v2 (EBITDA-based profit; interest 3.95%; useful life 35 years) | `docs/model_spec.md`; v1 logic error found by a sensitivity check |
| Fri 4 Dec | [AI] Data dictionary drafted, [BRAIN] fixed | `docs/data_dictionary.md` |
| Sat 5 Dec | [BRAIN] Screening finished at rank 60; `select` run again | 14 utilities (Velten r50 joined); short: regional operator 1 of 3, highly indebted 0 of 2 |
| Sat 5 Dec | [AI] Page finder, prompt v2, `derive_fields.py`, `check_inputs.py`; stress model rewritten (spec v5) ✔ 15 tests pass | Pipeline runs from PDF to model; dashboard sketch exists |
| Sun 6 Dec | [BRAIN] 3 gold reports labelled; [AI] prompt v2.1; ✔ Haiku vs Sonnet | Tie at 84.4%; Haiku chosen; full run started |
| Sun 6 Dec | [AI] ✔ Consistency check with a dry run of the model | Same accuracy, but opposite result for Neubrandenburg (D1); impossible ratio for Velten (D9) |

Still open from these days (carried into the plan below): demo utility (D7); KfW benchmark; references download; the old "hand-check Osnabrueck and Osterholz" TODO in ai_log.md is replaced by the gold-set labelling (Osnabrueck is out of the study).

## Plan 5–9 Dec – one toggle per day

Planned hours = daily time budget minus 1 h (planning rule above). Each day: open the day, then the tag you are working in.

<details>
<summary><b>Sat 05/12 – Finish data preparation, model code and dashboard sketch</b> (budget 7 h → plan 6 h) – done except demo utility and hand check</summary>

**Done when:** the sample and gold set are frozen, the gold set is labelled, `stress_model.py` runs spec v2 on any sampled utility, and a dashboard sketch exists.

<details>
<summary>[BRAIN] – 3 h</summary>

- [x] Review the documents (this session). *(0.5 h)*
- [x] Freeze the gold set before the screening of ranks 46–60. *(0.25 h)*
- [x] Demo utility (proposal Neubrandenburg) → D7. Which dashboard file to keep → Wed 09/12 cleanup. (done 7-8 Dec: D7, dashboard_v3.html)
- [x] Finish screening ranks 46–60 (10 rows wait for the report PDF), run `select` again, commit `data/sampling/`. If a cluster is still short, write that down as a result – do not keep screening forever. *(1 h)*
- [x] (done 6 Dec, 3 of 6) Hand-label the 6 gold-set reports: every field from data_dictionary.md, value + unit + printed page number. *(1.25 h)*

</details>

<details>
<summary>[AI] – 2.5 h</summary>

- [x] Claude updates `code/stress_model.py` (now spec v5). ✔ 15 tests pass. Your hand check is part of Mon 07/12, step 4. *(1.5 h)*
- [x] Keyword page-finder (Bilanz, Kapitalflussrechnung, Eigenkapital, Ergebnisabfuehrung) + extraction prompt v2 (builds on `prompts/extract_v1.txt`: fixed JSON; value, unit, page, exact label per field). *(0.5 h)*
- [x] Dashboard sketch: layout and data format for any utility (replaces the Osnabrueck version), filled with the demo utility. *(0.5 h)*

</details>

<details>
<summary>[AGENT] – 0.5 h</summary>

- [x] Report-link finder for the rows of ranks 46–60 that still miss a PDF; you download by hand (Unternehmensregister needs a captcha). *(0.5 h)*

</details>
</details>

<details>
<summary><b>Sun 06/12 – Test the extraction prompt on the gold set with two AI models</b> (budget 2 h → plan 1 h) – mostly done</summary>

**Done when:** one prompt + model is chosen with a measured accuracy, and the full extraction run has started. → Reached in the evening.

- [x] [BRAIN] Hand-label the gold set: 3 of 6 reports (Ettlingen, Neubrandenburg, EEV). The first 2 took about 1.5 h.
- [x] [AI] Prompt v2 → v2.1 (six traps met while labelling).
- [x] [AI] Run Haiku 5.5 and Sonnet 5.5 on the 3 reports. The free model gave no output.
- [x] [BRAIN] ✔ Score: both 84.4% of 64 fields, same 10 disagreements. Haiku 5.5 chosen (about 1/15 of the cost).
- [x] [AGENT] Full extraction run finished at 20:00 (14 utilities, USD 0.14). 8 of 14 are ready for the model.
- [x] [BRAIN] ✔ Check the 10 disagreements in the PDFs → moved to Monday (D4). (done 7 Dec)

What happened hour by hour: `docs/decisions.md`, "Day summary 6 Dec 2026".
</details>

<details>
<summary><b>Mon 07/12 – Decide, run the stress model on the sample, validate against KfW/PwC</b> (budget 5.5 h → plan 4.5 h) – re-planned 6 Dec (proposal)</summary>

**Done when:** D1-D9 are decided, all scenarios have run on every utility that passes the checks, and the model has passed the hand calculation and the KfW benchmark.

**Step 1 – Decide (0.75 h)**
- [x] [BRAIN] Take the 9 decisions in `archive/open_decisions_2026-12-06.md`. Logged in decisions.md, "Decisions (7 Dec 2026)". *(0.25 h)*
- [x] (done 7 Dec: Haiku 98.4%, Sonnet 96.9%) [BRAIN] ✔ Check the 10 disagreements in the PDFs, fill in `data/gold/adjudication.csv`, rescore. *(0.5 h)*

**Step 2 – Clean the numbers (1.5 h)**
- [x] [AI] Code changed: tau rule (D1), unusual-year flag (D2), EEV out (D3), debt not below zero (D9), no answer limit (r14). Backtest stays as it is (D8). ✔ 17 tests pass. *(you check the result)*
- [x] (done 7 Dec: 16 of 17, capex 4 of 4) [BRAIN] ✔ Hand-check 2 utilities outside the gold set (D5: Ribnitz-Damgarten, Lehrte). Label from the PDF before opening the AI output. Sheet: `data/gold/handcheck_labels.csv`, then `python3 code/score_handcheck.py`. *(0.5 h)*
- [x] [AGENT] Run `derive_fields.py` and `check_inputs.py` **with the options in archive/open_decisions_2026-12-06.md**. *(0.1 h)* (done 7 Dec)
- [x] [BRAIN] ✔ Fix the flagged rows in `corrections.csv` / `review_decisions.csv` (fix list in archive/open_decisions_2026-12-06.md: r15 signs, interest, capex; r14 rerun; r16 capex; r02 and r08 harmless flags). *(0.4 h)* (done 7 Dec)

**Step 3 – Run the model (0.25 h)**
- [x] [AI] `run_model.py`: capex plan / 1.5× / 2× / 3× × three owner policies (status quo, full retention, no injections), Querverbund stress where the data allow it. The one-year backtest runs along (D8). *(0.25 h)* (done 7 Dec; Querverbund cut, D11)

**Step 4 – Prove it (2 h)**
- [x] [BRAIN] ✔ Excel hand calculation of the demo utility (D7) for 3 years; compare with the code. *(0.75 h)* (done 7 Dec: 54 of 54)
- [x] [BRAIN] + [AI] ✔ KfW benchmark (**not built yet**): give the model one PwC group's starting values and compare the equity need with PwC (2025, p. 24, Tab. 7). *(1 h)* (done 7-8 Dec: docs/kfw_benchmark.md)
- [x] [BRAIN] Sanity check against Scope (2021: coverage 0.6× for the top 50). *(0.25 h)* (done 8 Dec: range check)

**Prompt cluster (D6), after the 10 disagreements are settled**
- [x] [BRAIN] ✔ Compare `prompts/extract_v2.txt` with `docs/model_spec.md` (Table 6) and `docs/data_dictionary.md` (sections 2 and 2b): is every piece of information the model needs in all three? Go field by field: name, definition, which year, sign, unit, what to do if missing. Two gaps are already known: (1) a "Jahresfehlbetrag" printed without a minus (r15) has no rule in the prompt or the dictionary; (2) the prompt does not say which year's payout belongs in `h_appropriation` (cause of D1). *(0.5 h)* (done 7 Dec: docs/working_notes/findings_2026-12-07.md, section 3)
- [x] [AI] Run the old prompt on the 3 gold reports: `python3 code/extract_llm.py --model anthropic/claude-haiku-5.5 --gold --prompt prompts/extract_v2_0.txt`, then `python3 code/score_extraction.py`. Benchmark: your corrected gold labels. *(10 min)* (done 7 Dec)

 If the day runs out: D6 and the Scope check move to Tuesday. Missing source downloads move to Wed 09/12. Never cut the hand checks or the KfW benchmark.
</details>

<details>
<summary><b>Tue 08/12 – Backtest, stress scenarios in the dashboard, interpretation</b> (budget 6 h → plan 5 h)</summary>

**Done when:** the backtest result is written down (pass or fail), and the dashboard shows the scenarios with a short interpretation and source links.

<details>
<summary>[BRAIN] – 2.25 h</summary>

- [x] Backtest: depends on D8. Recommended: the built one-year version (start from the prior-year column, predict the base year). It tests the mechanics, not the scenarios. *(0.25 h)* (done: D8, 3 utilities)
- [x] ✔ Interpret the backtest errors: where and why the model is off. *(0.5 h)* (done 8 Dec: docs/backtest.md)
- [x] Write the interpretation into the dashboard: who breaches 25%, when and why; what the transfer choice costs the city in years and EUR. *(1 h)* (done 8 Dec)
- [x] ✔ Check 5 random dashboard numbers against the results files and source pages. *(0.5 h)* (done 8 Dec)

</details>

<details>
<summary>[AI] – 2.75 h</summary>

- [x] Backtest: code exists in `run_model.py`; collect the errors in one table. Extra code only if D8 = older reports. *(0.5 h)* (done 8 Dec)
- [x] Neubrandenburg: official result and plan-profit case side by side (D7; data: `results/model/r05.json`, `plan_profit_case`). *(in the time below)* (done 8 Dec)
- [x] Charts: heatmap (utility × scenario, colour = breach year); transfer vs retention. *(0.75 h)* (done 8 Dec)
- [x] Build the dashboard (one HTML page or Streamlit): scenario selector, peer comparison, every number linked to its source page. *(1.5 h)* (done 8 Dec: dashboard_v3.html)
- [x] ✔ Gunzenhausen (r15) capex shows its data note next to the number (rule in docs/dashboard_prompt.md). (done 8 Dec)

</details>

Extension C (bank view: net debt / EBITDA is already computed) only if the day ends early. Monte Carlo was dropped on 5 Dec.
</details>

<details>
<summary><b>Wed 09/12 – Report, AI workflow, clean repo, fresh run, submit</b> (budget 7 h → plan 6 h)</summary>

**Done when:** the report and repo are submitted by 23:59.

<details>
<summary>[BRAIN] – 4.75 h</summary>

- [ ] Product documentation: README + docs (see docs/report_outline.md). *(1 h)*
- [ ] 5-page report: AI workflow + reflection. You write the arguments; Claude only for structure and editing. *(3 h)*
- [ ] Final read-through and submit. *(0.75 h)*

</details>

<details>
<summary>[AI] – 1.25 h</summary>

- [x] Add a list of requirements to the README (`pdfplumber`, OpenRouter key, macOS certificate note) – the missing packages cost time on 6 Dec. *(in the 0.5 h below)* (done 9 Dec)
- [x] Clean the repo: archive the Osnabrueck files, keep one dashboard file, update docs/document_map.md. *(0.5 h)* (done 8 Dec)
- [ ] ✔ Fresh clone → run the whole pipeline from scratch → compare with the committed results. *(0.75 h)*

</details>
</details>

## Where files live
See `docs/document_map.md` (all files, status and dependencies).

## Rules
- Cut order if behind: extension C → dashboard polish → mezzanine (sample size is already 14). **Never cut** validation (hand-checks, KfW benchmark, backtest) or logs.
- 5-min ai_log entry at the end of every day.
- New version of the AI outputs or the worksheet: change the path in `config/current_files.json`, not in the code. New scripts read it with `current(...)`; no dated file names in code.
- Scanned/messy reports → log as failed observation, move on.
- Any number in the report or dashboard must trace to a page in a source or to the code.

## References

Citation rule: (Author, year, p. x) with the page number printed in the document; laws by section; data by series code. Files: `references/` (list in `references/references.md`).

Agora Energiewende, Stiftung Klimaneutralitaet, & Dezernat Zukunft. (2025). *Investitionen in eine zukunftsfaehige Daseinsvorsorge: Von kleinen Stadtwerken bis zum Konzern - wie gelingt die Finanzierung der Energienetze?* https://www.agora-energiewende.de/publikationen/investitionen-in-eine-zukunftsfaehige-daseinsvorsorge

Brilon, S., & Brueggemann, A. (2025, November 10). *Finanzierungsbedarf fuer die regionale Energie- und Waermewende aus Sicht der Energieversorgungsunternehmen* (KfW Research Fokus Volkswirtschaft Nr. 519). KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Fokus-Volkswirtschaft/Fokus-2025/Fokus-Nr.-519-November-2025-Finanzierungsbedarf-Energiewende.pdf

Bundesnetzagentur. (2026). *Marktstammdatenregister: Oeffentliche Daten, Marktakteure (Marktfunktion Stromnetzbetreiber, Gasnetzbetreiber)* [Data set; licence dl-de/by-2-0]. Retrieved December 2, 2026, from https://www.marktstammdatenregister.de

Dezernat Zukunft, Stiftung Klimaneutralitaet, & Agora Energiewende. (2026). *Eigenkapital fuer die Energiewende: Ein "Deutschland-Standard" zur Staerkung der Kapitalbasis oeffentlicher Energieversorger*. https://www.agora-energiewende.de/fileadmin/Partnerpublikationen/2026/Eigenkapital-fuer-die-Energiewende-2026.pdf

PwC. (2025). *Wie laesst sich die Energie- und Waermewende finanzieren? Finanzierungsbedarf aus Sicht der Energieversorgungsunternehmen* [Study commissioned by KfW Bankengruppe]. KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Studien-und-Materialien/Finanzierungsbedarf-Energiewende.pdf

Statistisches Bundesamt (Destatis). (2026, April 1). *Kommunen verzeichnen im Jahr 2025 neues Rekorddefizit von 31,9 Milliarden Euro* (Pressemitteilung Nr. 114). https://www.destatis.de/DE/Presse/Pressemitteilungen/2026/04/PD26_114_71137.html
