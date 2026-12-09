# Stadtwerke Credit Monitor

FIN 6080 - AI in Finance, University of Mannheim (HWS 2026). Solo project by Daya. Format: venture / product.
*This README file is being aggregated from other documents of the projects by AI and reviewed by Daya.*

**Start here:** [`docs/product_documentation.md`](docs/product_documentation.md) explains the problem, the gap, the process map, the business model, the tests and the results. The `docs/model_spec.md` explaining details how the stress model is computing. To see the tool, open `dashboard_v3.html` in a browser.

## Customer and question
**Primary user:** a city that owns a Stadtwerk - its *Beteiligungsmanagement* (the office that manages the city's company holdings) or *Kaemmerei* (treasury). **Secondary users:** researchers and policy makers.

**Question:** When would a Stadtwerk's equity ratio fall below 25% (warning line) or 20% (bank covenant line) as transition investment rises, and how much does the city's profit transfer change that?

**Why it matters:** Stadtwerke need about EUR 47bn of extra equity by 2045, about EUR 40bn of it by 2035 (PwC, 2025, p. 3). Cities are their main shareholders, but many can hardly do without the profit of their Stadtwerk, let alone add equity (Brilon & Brueggemann, 2025, p. 4). Municipal budgets ran a record EUR 31.9bn deficit in 2025 (Destatis, 2026).

**The gap:** The studies work with groups of utilities (PwC, 2025, pp. 16-17; Agora Energiewende et al., 2025). DKB and BDO already compare single utilities, but not in public. I found no public tool that shows single, named Stadtwerke side by side, looks ahead to 2035 and tests the city's own choice about the profit transfer. This project does that for 13 utilities: AI reads the figures from the annual reports, code checks them and runs the stress test. Details and limits of this claim: `docs/product_documentation.md`.

## Process
Orange = human, blue = AI, green = code. In the running tool, AI is used in one step only: reading the figures.
```mermaid
flowchart LR
    A["Draw the sample<br/>code/1_sampling"]:::code --> B["Download the<br/>annual reports"]:::human
    B --> C["Find the pages<br/>code/2_extraction"]:::code --> D["Read the figures<br/>Claude Haiku 5.5"]:::ai
    D --> E["Automatic checks<br/>code/2_extraction"]:::code --> F["Review<br/>flagged values"]:::human
    F --> G["Stress model<br/>code/3_model"]:::code --> H["Dashboard<br/>code/5_dashboard"]:::code
    classDef human fill:#FDE7C8,stroke:#B26B00,color:#000;
    classDef ai fill:#DDE8FF,stroke:#2F5BB7,color:#000;
    classDef code fill:#DDF2E3,stroke:#2E7D4F,color:#000;
```
Full version with all nine steps: `docs/product_documentation.md`.

## Folder structure
| Folder / file | Contents |
|---|---|
| `dashboard_v3.html` | **The product.** One file, works offline |
| `code/1_sampling/` | Random draw and selection of the Stadtwerke; first feasibility check |
| `code/2_extraction/` | Find the pages, let the AI read the figures, convert and check them |
| `code/3_model/` | The stress model (`stress_model.py`) and its runs (`run_model.py`) |
| `code/4_tests/` | Unit tests, AI accuracy, Excel hand check, backtest, KfW/PwC benchmark, limitation tests |
| `code/5_dashboard/` | Builds the downloads and the dashboard |
| `code/shared/` | Small helpers used by several scripts |
| `config/` | Sampling rules (fixed before the random draw), page keywords, current file paths |
| `prompts/` | Exact extraction prompts, versioned |
| `data/raw/` | Register exports (MaStR) and the reports of the feasibility check |
| `data/sampling/` | Draw and selection with logs; annual reports of the candidates in `checklist/` |
| `data/pages/` | Report pages that were sent to the AI |
| `data/extracted/` | AI answers as received, corrections by hand |
| `data/gold/` | Figures read by hand: the answer key for the AI |
| `data/clean/` | Checked model inputs with page numbers |
| `results/` | Output of the model and of all tests |
| `downloads/` | Excel workbook and CSV files offered in the dashboard |
| `references/` | Cited sources; list in `references/references.md` |
| `archive/` | Old dashboard versions and early test files. Not needed to run anything |

### Documents in `docs/`
| Group | Files |
|---|---|
| **Product** | `product_documentation.md` (start here), `product_workflow.md` (customer journey), `dashboard_interpretation.md` (text shown in the dashboard) |
| **Method** | `sampling_method.md`, `data_dictionary.md` (every input field), `model_spec.md` (equations, assumptions, sources) |
| **Tests** | `kfw_benchmark.md`, `backtest.md`, `dashboard_review.md` |
| **AI workflow and decisions** | `ai_log.md` (prompt, output, check, error, fix), `decisions.md`, `AI_documents-change.md` (every file Claude changed), `project_plan.md` |
| **Report** | `report_outline.md` (text of the 5-page report) |
| **Background** | `working_notes/` (notes written along the way, partly outdated); the open decisions of 6 Dec are in `archive/open_decisions_2026-12-06.md` |

## Requirements
- **Python 3.10 or newer.** Most scripts use only the standard library.
- **Extra packages for three steps:**

| Package | Needed for | Install |
|---|---|---|
| `pdfplumber` (`pypdf` as fallback) | `code/2_extraction/find_pages.py`: reading the annual report PDFs | `pip3 install pdfplumber` |
| `openpyxl` | `code/5_dashboard/build_downloads.py`: the Excel workbook | `pip3 install openpyxl` |
| `certifi` (optional) | `code/2_extraction/extract_llm.py` on a Mac, see below | `pip3 install certifi` |

- **OpenRouter API key**, only for the paid AI step (`extract_llm.py`). Put `OPENROUTER_API_KEY=sk-or-...` in a file `.env` in the main folder, or export it in the terminal. `.env` is in `.gitignore` and never committed. The full run of 14 reports cost about USD 0.14 with Claude Haiku 5.5.
- **Mac certificate note.** Python from python.org on a Mac comes without HTTPS certificates, so the API call can fail with `CERTIFICATE_VERIFY_FAILED`. `extract_llm.py` then uses `certifi` if installed, otherwise the Mac's own file `/etc/ssl/cert.pem`. Verification stays on. If it still fails, run `Install Certificates.command` in the Python folder under Applications once.
- **Excel**, only to store the formula results in the downloaded workbook (see "Dashboard" below).
- **PDFs:** the annual reports of the sample are in `data/sampling/checklist/`, so the page finder can be rerun. Only the reports of the first feasibility check (`data/raw/*.pdf`) are not in the repo; their links are in `data/sources.csv`.

## How to rerun
Run all commands from the main folder. **Quick check without the PDFs and without cost:** start at `derive_fields.py` below; the AI answers of the full run are in the repo, so the results must come out the same (checked with a fresh clone on 9 Dec 2026). The scripts read the current AI outputs and worksheet from `config/current_files.json`. New version of one of these? Change the path there, not in the code.

Sampling:
```bash
python3 code/1_sampling/sample_stadtwerke.py draw --input data/raw/mastr/mastr_strom_2026-12-02.csv data/raw/mastr/mastr_gas_2026-12-02.csv
python3 code/1_sampling/sample_stadtwerke.py select
python3 code/1_sampling/feasibility_checks.py
```
Extraction, stress model and tests:
```bash
python3 code/2_extraction/find_pages.py                                             # needs pdfplumber
python3 code/2_extraction/extract_llm.py --model anthropic/claude-haiku-5.5 --all   # needs OPENROUTER_API_KEY (environment or .env); costs money
python3 code/2_extraction/derive_fields.py
python3 code/2_extraction/check_inputs.py
python3 code/3_model/run_model.py
python3 code/4_tests/test_stress_model.py   # 17 tests; they need data/clean/inputs/_demo_musterstadtwerk.csv (made-up test utility, do not delete)
```
Dashboard:
```bash
python3 code/5_dashboard/dashboard_extras.py
python3 code/5_dashboard/build_downloads.py    # needs openpyxl; afterwards open and save the workbook once in Excel, so that the formula results are stored
python3 code/5_dashboard/build_dashboard.py   # run it again after saving the workbook, so the dashboard offers the saved version
```

## Old and new paths
The folders were reorganised on 8 Dec 2026. The logs keep the old paths.

| Old | New |
|---|---|
| `code/<script>.py` | same name, in one of the subfolders of `code/` |
| `dashboard.html`, `dashboard_v2.html` and their templates | `archive/dashboard_versions/` |
| `data/osnabrueck_inputs.csv`, `results/osnabrueck_results.json`, `data/extracted/raw/r02.json` | `archive/old_tests/` |
| `docs/open_decisions_2026-12-06.md`, `data/extracted/proposed_corrections_2026-12-07.csv` (moved 9 Dec) | `archive/` |
| `docs/`: `idea_critical.md`, `findings_2026-12-07.md`, `decision_2026-12-07.md`, `dashboard_prompt.md`, `business_model_options.md`, `document_map.md` | `docs/working_notes/` |

## Status
- 2026-11-30: Feasibility check on 5 utilities (conditional GO). Customer, gap evidence and scenario design decided.
- 2026-12-02/03: Sampling rules fixed, random draw, screening of candidates.
- 2026-12-04: Hand check of the sample (13 utilities); Eigenbetriebe excluded; gold set fixed by rule; model spec v2; citation system and `references/` folder.
- 2026-12-05: Screening stopped at rank 60 (14 utilities). Page finder, extraction prompt v2, input checks; stress model rewritten to model spec v5 (15 tests pass).
- 2026-12-06: 3 gold reports labelled by hand; Claude Haiku 5.5 chosen over Sonnet 5.5 (same accuracy, about 1/15 of the cost); full extraction started. Open points: `archive/open_decisions_2026-12-06.md`.
- 2026-12-07: 13 of 14 utilities ready for the model; stress model run; Excel hand check (54 of 54 values equal); KfW/PwC benchmark (pass rule failed, see `docs/kfw_benchmark.md`).
- 2026-12-08: Backtest; dashboard v1 to v3 (`docs/dashboard_review.md`); folders reorganised, all results unchanged.
- 2026-12-09: Open notes closed (`docs/decisions.md`, "Confirmations before submission"); README requirements; pipeline rerun and fresh-clone test: model results unchanged.
- Submission target: Wed 9 Dec 2026, 23:59 (hard deadline Thu 10 Dec, 12:00).

## Data source note (MaStR)
Source: Bundesnetzagentur, Marktstammdatenregister (www.marktstammdatenregister.de), public list of market actors with market function "Stromnetzbetreiber" and "Gasnetzbetreiber", downloaded on 02.12.2026. Licence: dl-de/by-2-0 (www.govdata.de/dl-de/by-2-0). Data changed: duplicates removed, filtered by keyword, randomly reordered. The cluster rule follows Agora Energiewende et al. (2025).

## References

Agora Energiewende, Stiftung Klimaneutralitaet, & Dezernat Zukunft. (2025). *Investitionen in eine zukunftsfaehige Daseinsvorsorge: Von kleinen Stadtwerken bis zum Konzern - wie gelingt die Finanzierung der Energienetze?* https://www.agora-energiewende.de/publikationen/investitionen-in-eine-zukunftsfaehige-daseinsvorsorge

Brilon, S., & Brueggemann, A. (2025, November 10). *Finanzierungsbedarf fuer die regionale Energie- und Waermewende aus Sicht der Energieversorgungsunternehmen* (KfW Research Fokus Volkswirtschaft Nr. 519). KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Fokus-Volkswirtschaft/Fokus-2025/Fokus-Nr.-519-November-2025-Finanzierungsbedarf-Energiewende.pdf

Bundesnetzagentur. (2026). *Marktstammdatenregister: Oeffentliche Daten, Marktakteure (Marktfunktion Stromnetzbetreiber, Gasnetzbetreiber)* [Data set; licence dl-de/by-2-0]. Retrieved December 2, 2026, from https://www.marktstammdatenregister.de

PwC. (2025). *Wie laesst sich die Energie- und Waermewende finanzieren? Finanzierungsbedarf aus Sicht der Energieversorgungsunternehmen* [Study commissioned by KfW Bankengruppe]. KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Studien-und-Materialien/Finanzierungsbedarf-Energiewende.pdf

Statistisches Bundesamt (Destatis). (2026, April 1). *Kommunen verzeichnen im Jahr 2025 neues Rekorddefizit von 31,9 Milliarden Euro* (Pressemitteilung Nr. 114). https://www.destatis.de/DE/Presse/Pressemitteilungen/2026/04/PD26_114_71137.html
