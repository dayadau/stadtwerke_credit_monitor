# Document map - what each file is, what depends on what, how to review

Written 4 Dec 2026 by Claude, updated 6 Dec 2026 (evening). Status = state after tonight's updates.

## 1. Reading order for 7 Dec (three steps)

| Step | Read | Why | Time |
|---|---|---|---|
| **1. What happened** | `docs/decisions.md`, "Day summary 6 Dec 2026" | One table with the whole day and what changed against the plan | 5 min |
| **2. What to decide** | `archive/open_decisions_2026-12-06.md` (D1-D9) and the fix list | D1, D2, D3 and D9 change the results, so decide them before the model run | 15 min |
| **3. What to do** | `docs/project_plan.md`, Mon 07/12 | Four steps for the day | 5 min |

You can **skip** everything marked "outdated" or "archive" in section 3.

## 2. How the files depend on each other

Read an arrow as "feeds into". If a file on the left changes, the files on the right must be checked.

```mermaid
flowchart LR
    subgraph RULES["1 - Rules"]
        PLAN[project_plan.md]
        DEC[decisions.md]
    end
    subgraph DATA["2 - Data"]
        CFG[config/sampling_rules.json]
        SM[sampling_method.md]
        SAMP[sample_stadtwerke.py]
        WS[candidates_worksheet_handcheck_20261205.csv]
        SF[sample_final.csv]
        DD[data_dictionary.md]
        PR[prompts/extract_v2.txt - v2.1]
        EX[extraction: extract_llm.py, derive_fields.py, check_inputs.py]
    end
    subgraph MODEL["3 - Model"]
        IC[idea_critical.md]
        MS[model_spec.md]
        CODE[stress_model.py + run_model.py]
        RES[results + dashboard - to rebuild]
    end
    subgraph STORY["4 - Story"]
        RO[report_outline.md]
        PW[product_workflow.md]
        RD[README.md]
        AL[ai_log.md]
    end
    REF[references/references.md]

    DEC --> SM & DD & MS & PLAN & RO
    CFG --> SM --> SAMP
    WS --> SAMP --> SF
    SF -->|gold set rule| PLAN
    SF --> EX
    DD --> PR --> EX --> CODE
    IC --> MS
    DD <-->|same input fields| MS
    MS --> CODE --> RES
    RES --> RO
    PW --> RD
    PW --> RO
    AL --> RO
    REF -.cited by.-> MS & DD & DEC & RO & SM & RD
```

The three most important chains:
1. **Sample chain:** sampling_rules.json -> sampling_method.md -> sample_stadtwerke.py (+ hand-checked worksheet) -> sample_final.csv -> gold set and extraction.
2. **Model chain:** data_dictionary.md (fields) <-> model_spec.md (equations) -> stress_model.py -> results -> dashboard -> report.
3. **Report chain:** decisions.md + ai_log.md + results -> report_outline.md -> the 5-page report.

## 3. All files, with status

### Documents (`docs/`, root)

| File | What it is | Status | Depends on | Used by |
|---|---|---|---|---|
| `README.md` | Entry point of the repo | Current (updated 6 Dec) | product_workflow, plan | Grader, handover |
| `docs/document_map.md` | This file | Current (6 Dec) | all | You |
| `docs/project_plan.md` | Work plan with tagged tasks | Current (re-planned 6 Dec for 7 Dec) | decisions | Daily work |
| `docs/decisions.md` | Log of decisions, observations, corrections | Current (log; newest at the bottom) | - | All docs, report (limitations) |
| `docs/ai_log.md` | Log of every AI step: prompt, check, error, fix | Current (log, up to 6 Dec) | - | Report section B1-B3 |
| `docs/sampling_method.md` | How the sample is drawn and rerun | Current (6 Dec): 14 utilities | sampling_rules.json, decisions | sample_stadtwerke.py, report A3 |
| `docs/data_dictionary.md` | Every input field: where in the report, fallbacks, sources | Current (6 Dec): `unit_prior` added; open: Coenenberg pages, tau rule (D1) | decisions | Extraction prompt v2, model_spec |
| `docs/model_spec.md` | The stress model (v5): equations, assumptions, examples, tests | Current (v5, 5 Dec; text update 6 Dec); open: demo utility (D7), tau rule (D1) | data_dictionary, idea_critical, decisions | stress_model.py, report A4 |
| `docs/idea_critical.md` | Your Q&A notes on the PwC study | Your notes (background); page references added at the end | PwC (2025b) | model_spec section 2 |
| `docs/report_outline.md` | Outline of documentation + 5-page report | Current (6 Dec): gold-set results and new AI examples added; other [TODO] wait for results | everything | Final report |
| `docs/product_workflow.md` | Customer journey: who does what | Current | - | README, report A2 |
| `archive/open_decisions_2026-12-06.md` | 9 open decisions with options, pros and cons, and the fix list | **New - read first on 7 Dec** | all | decisions |
| `docs/AI_documents-change.md` | Log of every file Claude created or changed | Current (log) | - | Report B3 |
| `docs/working_notes/business_model_options.md` | Draft options for the business model | A + B chosen 8 Dec (decisions.md) | - | Report A2 |
| `docs/dashboard_prompt.md` | Your brief for the dashboard | Current (your notes) | - | Dashboard |
| `references/references.md` | Master list of all sources, file names, download status | New | - | All docs |

### Code, config, data

| File | What it is | Status |
|---|---|---|
| `config/sampling_rules.json` | Seed, thresholds, quotas | **Fixed - never change** |
| `config/current_files.json`, `code/current_files.py` | Names the current AI outputs and worksheet; the scripts read it | **Change the path here when a new version becomes the current one** |
| `config/exclude_keywords.txt` | Non-municipal operators removed | Fixed |
| `code/sample_stadtwerke.py` | Sampling (draw + select), v1.1 | Current |
| `code/stress_model.py` | Stress model | Current (v2.0, spec v5) |
| `code/run_model.py`, `code/test_stress_model.py` | All model runs; 15 tests | Current. KfW benchmark not built |
| `code/find_pages.py`, `config/page_keywords.json` | Page finder | Current; needs `pdfplumber` |
| `code/extract_llm.py`, `code/fields.py` | Extraction runner (OpenRouter) and field list | Current (6 Dec) |
| `code/derive_fields.py`, `code/check_inputs.py` | AI output -> model inputs; automatic checks | Current. Read `config/current_files.json` since 7 Dec, no options needed |
| `code/convert_gold.py`, `code/score_extraction.py` | Gold labels and accuracy score | Current (6 Dec) |
| `data/gold/` | Hand labels (3 reports) and `adjudication.csv` | 10 rows still to check (D4) |
| `data/extracted/raw/<model>/` | AI outputs per model | Current. `data/extracted/raw/r02.json` is the old 5 Dec test |
| `results/extraction/` | Accuracy scores; round 1 frozen | Current |
| `data/clean/` | Model inputs of all 14 utilities | Current (6 Dec, 20:00); 8 of 14 ready, fix list open |
| `results/model/` | Model results | **Only the made-up demo utility so far** |
| `code/build_dashboard.py`, `code/dashboard_template.html` | Dashboard builder and its layout | Current (8 Dec) |
| `code/feasibility_checks.py` | Feasibility ratio checks (30 Nov) | Historical evidence, keep |
| `code/ascii_text.py` | Umlaut-to-ASCII helper | Current |
| `dashboard.html` | The dashboard (13 utilities); open this one | Current (8 Dec) |
| `results/osnabrueck_results.json`, `data/osnabrueck_inputs.csv` | Osnabrueck test run | **Archive** - development test only (decisions.md, 4 Dec) |
| `data/sampling/candidates_worksheet_og.csv` | Worksheet as drawn (2 Dec) | Evidence, keep unchanged |
| `data/sampling/candidates_worksheet.csv` | Screened worksheet (3 Dec) | **Superseded** by the hand-check version |
| `data/sampling/candidates_worksheet_handcheck.csv` | Hand-checked worksheet (4 Dec) | Superseded |
| `data/sampling/candidates_worksheet_handcheck_20261205.csv` | Final worksheet (5 Dec) | **Current** - the last `select` run read this file (selection_log.json) |
| `data/sampling/sample_final.csv`, `selection_result.csv`, `selection_log.json` | Result of `select` (14 utilities) | Current |
| `data/sampling/checklist/*.pdf` | Downloaded reports of the candidates | Current (input for extraction) |
| `data/sources.csv` | Report links of the feasibility run | Historical |
| `data/sources_sampling.csv` | Report links of the sample | Current |
| `data/clean/feasibility_*.csv`, `Feasibility Tabel Check.xlsx` | Feasibility extraction and your hand check | Historical evidence, keep |
| `prompts/extract_v1.txt` | Extraction prompt v1 (feasibility) | Historical |
| `prompts/extract_v2.txt` | Extraction prompt, now v2.1 (core + helper fields, traps T1-T6) | Current (6 Dec); tested on 3 gold reports |
| `references/*.pdf`, `references/Bundesbank_2026-12-04_SUD154-...csv` | Downloaded sources and the interest-rate export | Current; see references.md for what is still missing. `PwC_2023_...pdf` looks damaged - check it |

### Copies in the claude.ai project (not in the repo)

| Project doc | Status |
|---|---|
| `claude/stadtwerke-credit-monitor-plan.md`, `-report-outline.md`, `-document-map.md`, `-open-decisions.md` | Mirrors of the repo files, updated 6 Dec. **The repo version wins** if they ever differ |
| `claude/stadtwerke-model-spec.md`, `-data-dictionary.md`, `-sampling-method.md`, `-product-workflow.md`, `-prompt-extract-v2.txt` | Older mirrors, not updated on 6 Dec. Use the repo version |
| `claude/stadtwerke-literature-map.md` | Reading list by model part. For citations use `references/references.md`; keep this for background reading |
| `claude/osnabrueck-test-run.md` | **Archive** (Osnabrueck excluded) |

## 4. Open decisions

All open decisions are in `archive/open_decisions_2026-12-06.md`. From the 5 Dec list: the gold set was frozen (5 Dec) and then cut to 3 (6 Dec), and the days were re-planned. Still open: demo utility (now D7) and which dashboard file to keep (Wed 09/12 cleanup).
