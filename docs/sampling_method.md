# Sample selection - method and how to rerun
*This has been created by AI and reviewed by Daya following the prompt, specifying the purpose and outlining the content of this document.*

**Initial Goal**: pick about 20 German Stadtwerke (plus reserves) with written rules, so that the choice is random within each type of utility and can be reproduced by anyone.
**Status 6 Dec 2026**: 14 utilities in the sample. Ranks 46-60 were screened on 5 Dec because three clusters were short; Stadtwerke Velten (rank 50) joined, so small wealthy is now 2 of 2. Still short: regional operator 1 of 3, highly indebted 0 of 2. Screening stopped at rank 60 for time reasons (decisions.md, 5 Dec).

## 1. Sampling pool

**Source:** Marktstammdatenregister (MaStR) of the Bundesnetzagentur, public list of market actors, filtered by market function "Stromnetzbetreiber" and, separately, "Gasnetzbetreiber" (Bundesnetzagentur, 2026). This is the same register Agora Energiewende et al. (2025) used to build their list of energy utilities.

**How to download:**
1. marktstammdatenregister.de -> "Oeffentliche Daten" -> "Marktakteure".
2. Filter "Marktfunktion" *entspricht* "Stromnetzbetreiber" -> "Filter uebernehmen" -> "Neu laden" -> export the table as CSV.
3. Repeat with "Gasnetzbetreiber".
4. Save as `data/raw/mastr/mastr_strom_YYYY-MM-DD.csv` and `data/raw/mastr/mastr_gas_YYYY-MM-DD.csv` (date = download date). Do not edit the files.

Licence: the MaStR data are published under the Data licence Germany - Attribution - Version 2.0 (dl-de/by-2-0). Free use, also commercial, as long as the source note below is given. Because the script changes the data (duplicates removed, filtered, reordered), the note says so.

Source note (README, dashboard and report):

> Source: Bundesnetzagentur, Marktstammdatenregister (www.marktstammdatenregister.de), public list of market actors with market function "Stromnetzbetreiber" and "Gasnetzbetreiber", downloaded on 02.12.2026. Licence: dl-de/by-2-0 (www.govdata.de/dl-de/by-2-0). Data changed: duplicates removed, filtered by keyword, randomly reordered.

## 2. Rules fixed before the draw

All rules live in `config/` and were written before any name was drawn:

| Rule | File | Value |
|---|---|---|
| Random seed | `sampling_rules.json` | 20261202 (date the rules were fixed) |
| Candidate list size | `sampling_rules.json` | 45 |
| Cluster thresholds | `sampling_rules.json` | Agora Energiewende et al. (2025, Abb. 10): total assets < EUR 50m small, > EUR 500m large; equity ratio < 20% low, > 75% high; supra-regional from 15 municipalities served |
| Quotas per cluster | `sampling_rules.json` | public energy groups 0 and private groups 0 (out of scope, decisions.md 3 Dec), medium-sized Stadtwerke 7, regional operators 3, small classic 4, small highly indebted 2, small wealthy 2 |
| Reserves | `sampling_rules.json` | 2 per cluster |
| Non-municipal operators removed | `exclude_keywords.txt` | airports, industrial parks, railway, transmission grid operators |
| Eligibility | script | majority public owner, HGB accounts, Jahresabschluss + Lagebericht online (incl. Unternehmensregister), text PDF (not scanned) |
| Eigenbetriebe excluded (added 4 Dec, **after** the draw) | worksheet column `exclude_reason`, script v1.1 | An Eigenbetrieb is not a legal entity; the city carries its debt directly. Deviation from the pre-set rules, logged in decisions.md |

## 3. What the script does

`code/1_sampling/sample_stadtwerke.py` (v1.1), Python standard library only.

**Step `draw`**
1. Reads both MaStR exports and stacks them.
2. Sorts all rows by a normalised name before anything else, so the row order of
   the export cannot change the result.
3. Removes duplicates (same company in the power and gas list; legal forms such as
   GmbH/AG are ignored when comparing names) -> `frame_duplicates.csv`.
4. Removes operators whose name contains an exclusion keyword -> `frame_excluded.csv`.
5. Shuffles the **whole** remaining frame with the fixed seed (`random.Random(seed).shuffle`)
   -> `random_order_full.csv`. The first 45 rows -> `candidates_worksheet.csv`.
6. Writes `draw_log.json`: seed, SHA-256 fingerprint of every input file, of the
   rules and of the script, and the row count after each step.

**Manual screening (human step)**
1. Access note: many candidates (25+ of the first 45) publish their accounts only in the Unternehmensregister, which asks for a captcha before each download. Claude's tools cannot pass it, so these reports were downloaded by hand (ai_log.md, 3 Dec). This is the slowest part of the screening.
2. Go down the worksheet in rank order and fill in:
- Parent company,
- Majority public owner (y/n)
- HGB (y/n)
- Report online (y/n)
- Text PDF (y/n)
- Latest fiscal year
- Total assets (EUR m)
- Equity ratio (%)
- Municipalities served (only for EUR 50-500m utilities; definition in decisions.md, 4 Dec)
- Source URL.

Use the parent company's accounts, as Agora does. The hand-checked version is stored as `data/sampling/candidates_worksheet_handcheck_20261205.csv` (final, 5 Dec; the 4 Dec version is kept as evidence).

**Step `select`**
1. Checks eligibility; failures are logged with the reason.
2. Treats two candidates with the same parent company as one (the lower rank counts).
3. Sorts each eligible candidate into an Agora cluster with the fixed thresholds.
4. Walks down the random order: the first candidates in each cluster fill the quota,
   the next two become reserves, the rest are logged as "quota full".
5. Writes `sample_final.csv`, `selection_result.csv` (every candidate with status
   and reason) and `selection_log.json` (incl. which worksheet was read).
6. If a cluster is still short, the rule is: continue screening in
   `random_order_full.csv` from the next rank, add those rows to the worksheet, and
   run `select` again. Never jump ahead to a name you prefer.

A sampled utility that later fails (e.g. a scanned report found during extraction, or a core field `not_found`, see data_dictionary.md section 2a) is replaced by the first reserve of the same cluster, and the swap is logged.

## 4. How to rerun

```bash
python code/1_sampling/sample_stadtwerke.py draw --input data/raw/mastr/mastr_strom_2026-12-02.csv data/raw/mastr/mastr_gas_2026-12-02.csv
# fill in the worksheet
python code/1_sampling/sample_stadtwerke.py select   # worksheet: config/current_files.json; draw writes candidates_worksheet_new_draw.csv
```

Same input files + same `config/` -> same random order and same sample. The SHA-256 values in `draw_log.json` show whether the input files are unchanged.

## 5. Where the files live in the repo

```
stadtwerke-credit-monitor/
|-- code/
|   `-- sample_stadtwerke.py          # the sampling script (draw + select)
|-- config/                           # rules, fixed BEFORE the draw
|   |-- sampling_rules.json           # seed, n, Agora thresholds, quotas, reserves
|   `-- exclude_keywords.txt          # non-municipal operators to drop
|-- data/
|   |-- raw/mastr/                    # MaStR downloads, never edited
|   `-- sampling/                     # written by the script (+ your worksheets)
|       |-- draw_log.json             # seed + file fingerprints + counts (step draw)
|       |-- frame_duplicates.csv
|       |-- frame_excluded.csv
|       |-- random_order_full.csv     # the whole frame in random order
|       |-- candidates_worksheet_og.csv        # as drawn (evidence)
|       |-- candidates_worksheet_handcheck.csv # hand-checked, 4 Dec (evidence)
|       |-- candidates_worksheet_handcheck_20261205.csv # final, read by select
|       |-- selection_result.csv      # every candidate + status + reason
|       |-- selection_log.json
|       `-- sample_final.csv          # the sampled utilities
`-- docs/
    `-- sampling_method.md            # this file
```

Commit every file above, including the logs; they are the evidence that the draw was not hand-picked.

## 6. What this sample is and is not

- It is a **stratified random sample** (random within each cluster, fixed quotas).
- It is not proportional to Germany: medium utilities are deliberately over-represented compared with their share of all ~870 utilities, because they carry much of the investment and publish fuller reports.
- Results describe the sampled utilities and the spread within clusters. They are not national estimates.
- Selection bias: only utilities with reports online can be included. These may be larger or healthier than average.
- **One rule was added after the draw: Eigenbetriebe out (4 Dec).** Rules should be fixed before the draw, so this is a deviation and is stated openly. What it does and does not affect:
  - *Randomness is kept.* The draw put the whole frame in a random order. Removing every candidate with a given legal form leaves the others in a random order, because the legal form has nothing to do with the rank. The other eligibility checks (HGB, report online, text PDF) work the same way: they are also applied after the draw, during screening.
  - *The population changes.* Results now describe Stadtwerke that are their own legal entity, not Eigenbetriebe (where the city carries the debt directly).
  - *The real risk is researcher choice.* The rule was decided after seeing the candidates, so in principle it could have been chosen to drop a utility on purpose. Three things limit this: the reason does not depend on any result (for an Eigenbetrieb, "when must the city step in" does not apply in the same way); the rule applies to every candidate, not only one; and its effect was checked (next point). Open: confirm that every eligible candidate, including ranks 46-60, was checked for Eigenbetrieb status, not only the two that were noticed.
  - *Check (5 Dec).* `select` was run on the same worksheet with and without the rule. Only one sample member changes: Hollfeld (rank 42) would be small_highly_indebted #1. Landau a.d.Isar (rank 38) would only be "quota full". All other statuses are identical, and the run with the rule reproduces the committed `sample_final.csv` exactly. So the empty highly-indebted cluster (0 of 2) is partly caused by this rule; say so in the report.
  - *No new draw.* Drawing again with a new seed after seeing the candidates would be worse: it is exactly the "try seeds until the sample looks nice" problem, and it would throw away the hand screening.
- **A definition was also fixed after seeing the candidates:** "municipalities served" = present-day political municipalities in which the utility runs its own grid (decisions.md, 4 Dec). It decides between medium-sized Stadtwerk and regional operator. Only Halberstadt (rank 12) is sensitive: counting villages instead would make it a regional operator and move Villingen-Schwenningen into the sample.
- Cluster thresholds are Agora's, but applied to newer accounts than Agora's 2021 data, so a utility can fall in a different cluster than in the Agora study.
- MaStR lists grid operators. Many are grid subsidiaries ("... Netz GmbH"). The parent company is mapped by hand during screening.

## References

Citation rule: (Author, year, p. x) with the page number printed in the document; laws by section; data by series code. Files: `references/` (list in `references/references.md`).

Agora Energiewende, Stiftung Klimaneutralitaet, & Dezernat Zukunft. (2025). *Investitionen in eine zukunftsfaehige Daseinsvorsorge: Von kleinen Stadtwerken bis zum Konzern - wie gelingt die Finanzierung der Energienetze?* https://www.agora-energiewende.de/publikationen/investitionen-in-eine-zukunftsfaehige-daseinsvorsorge

Bundesnetzagentur. (2026). *Marktstammdatenregister: Oeffentliche Daten, Marktakteure (Marktfunktion Stromnetzbetreiber, Gasnetzbetreiber)* [Data set; licence dl-de/by-2-0]. Retrieved December 2, 2026, from https://www.marktstammdatenregister.de
