# Data dictionary – Stadtwerke Credit Monitor
*This has been created by AI and reviewed by Daya following the prompt, specifying the purpose, updating after extract test and outlining the content of this document.*

Draft 3 Dec 2026. Updated 5 Dec 2026: metadata (section 1b), not_found rules (section 2a), helper fields (section 2b), check 5, field 9 dropped; evening: one input file per utility (section 1c). Updated 6 Dec 2026: `unit_prior` (prompt v2.1). Updated 7 Dec 2026: field 14, latest year only (D1); check 6, unusual base year (D2).
One entry per input field of `code/3_model/stress_model.py`.
For each field: what it means, where it is in the report, which words to search for, and what to do if it is not printed.
Every rule names its source. Rules that are **our own choice** (no outside source) are marked as such.

## 1. General rules (apply to every field)

| Rule | What we do | Source |
|---|---|---|
| Which accounts | Parent company's group accounts (Konzernabschluss) if they exist, otherwise the single-entity accounts (Einzelabschluss). Record which one in `entity_type`. | Same rule as the sample (docs/sampling_method.md, following Agora) |
| Accounting standard | HGB only. IFRS reports are out of the main sample. | decisions.md, 30 Nov (MVV off by 4.7 pp) |
| Years | Copy both columns: current year ("Geschaeftsjahr") and prior year ("Vorjahr"). | HGB § 265(2): prior-year figures must be shown |
| Units | The AI copies the number **exactly as printed**, plus the unit header (€, EUR, T€, TEUR, Mio. €). Python converts everything to EUR m. Units can change inside one report (Osnabrueck: balance sheet in € with cents, cash flow statement in T€). They can also differ between the two year columns (EEV: current year in €, prior year in T€); then the AI fills `unit_prior`. | Our rule |
| Signs | Python stores amounts as positive numbers (capex, interest, transfers). The AI copies the sign as printed. | Our rule |
| Who calculates | **The AI never calculates.** It copies value + unit + page + exact label. All sums, conversions and fallbacks below are done in Python. | Our rule (keeps every number traceable to a page) |
| Who extracts what | The AI copies **core fields** (section 2) and **helper fields** (section 2b). It never chooses between fallback rules; `derive_fields.py` does. | Our rule (5 Dec) |
| Pages | Two page numbers per value: `page_pdf` (position in the PDF file, from the page finder; used for the dashboard link) and `page_printed` (number printed on the page; used for citations). They often differ because of cover pages. | Our rule (5 Dec) |
| Status | Set by `derive_fields.py`: `found` = copied from one line. `calculated` = built by a fallback rule from helper fields (inputs listed in `note`). `not_found` = neither works. The model's defaults for `not_found` fields (section 2a) are applied in `stress_model.py`, which records them as `assumed` in the column `input_status` of the results. | Our rule |

## 1b. Metadata (one set per report)

| Field | Meaning | Who fills it |
|---|---|---|
| `utility_id` | ID from `data/sampling/sample_final.csv` | Code (from file name) |
| `report_file` | PDF file name in `data/sampling/checklist/` | Code |
| `fiscal_year` | Base year = "Geschaeftsjahr" column | AI |
| `entity_type` | `group` (Konzernabschluss) or `single` (Einzelabschluss) | AI |
| `accounting_standard` | `HGB` or `IFRS` (IFRS -> excluded) | AI |
| `pl_layout` | `GKV` (Gesamtkostenverfahren) or `UKV` (Umsatzkostenverfahren) | AI |
| `has_cash_flow_statement` | y / n | AI |
| `has_profit_transfer_agreement` | y / n, with the quote that says so | AI |
| `prompt_version`, `model`, `run_date` | Which prompt and LLM produced the raw JSON | Code |

Every value (core and helper) is stored with: `value_current`, `value_prior`, `unit`, `unit_prior` (only if the prior-year column has another unit), `page_pdf`, `page_printed`, `label` (exact text), `status`, `note`.

## 1c. The input file per utility (decided 5 Dec 2026)

`derive_fields.py` writes **one file per utility**: `data/clean/inputs/<utility_id>.csv`. It is the only file `stress_model.py` reads, and it holds everything about that utility in one place.

| Column | Meaning |
|---|---|
| `field` | Metadata name (section 1b) or field name (section 2) |
| `value` | Base-year value. Amounts in **EUR m** (converted by Python) |
| `prior` | Prior-year value (used by the backtest) |
| `unit` | `EUR m`, `share` (tau0), `%`, `years`, `text` |
| `status` | `meta` for metadata rows; otherwise `found` / `calculated` / `not_found` (section 1), or `reported` / `calculated` for `tau0` |
| `rule` | Which rule filled the value (printed line, fallback, ...) |
| `page_pdf`, `page_printed` | Pages (section 1) |
| `label` | Exact text of the line in the report |
| `note`, `flags` | Notes from the AI and flags raised by `derive_fields.py` |

Rows: metadata first (`utility_id`, `fiscal_year`, `entity_type`, `pl_layout`, `has_cash_flow_statement`, `cluster`, `transfer_status`, `review`), then the model fields of section 2, the derived fields `tau0` (field 14) and `planned_capex_per_year` (field 17), and the helpers used by the checks. The overview tables `data/clean/inputs.csv` and `inputs_long.csv` are still written for `check_inputs.py`.
The made-up utility of model_spec Section 8 is stored in the same layout as `data/clean/inputs/_demo_musterstadtwerk.csv` (files starting with `_` are not part of the study).

## 2. Fields

### Balance sheet (Bilanz)

**1. `total_assets` – Bilanzsumme**
- Meaning: total of the balance sheet. Assets side = liabilities-and-equity side.
- Where: last line of the balance sheet (Bilanz). Often has **no label** (Osnabrueck) or appears only in the text (Osterholz).
- Search: "Bilanzsumme", "Summe Aktiva", "Summe Passiva", last line of the Passiva column.
- Fallback: add up the main asset groups A–E (helper `h_asset_groups`: Anlagevermoegen, Umlaufvermoegen, Rechnungsabgrenzungsposten, aktive latente Steuern, aktiver Unterschiedsbetrag) and check that the same total comes out on the Passiva side. Status `calculated`.
- Source: HGB § 266(2)–(3), the required layout of the balance sheet.

**2. `equity` – Eigenkapital**
- Meaning: total equity. In group accounts this includes the minority owners' share ("nicht beherrschende Anteile").
- Where: Passiva, item "A. Eigenkapital".
- Search: "A. Eigenkapital", "Eigenkapital gesamt", "Summe Eigenkapital"; for a GmbH & Co. KG: "Kapitalanteile".
- Fallback: add up the parts (helper `h_equity_parts`): Gezeichnetes Kapital (or Kapitalanteile), Kapitalruecklage, Gewinnruecklagen, Gewinn-/Verlustvortrag, Jahresueberschuss/-fehlbetrag (or Bilanzgewinn), and in group accounts the minority share. Status `calculated`.
- Source: HGB § 266(3) A (parts of equity); § 264c(2) (equity of a KG such as Osterholz); § 307(1) (minority share shown inside group equity).

**3. `special_item_grants` – Sonderposten for investment grants**
- Meaning: grants received for building assets (public subsidies, customers' Baukostenzuschuesse). They sit between equity and liabilities and are released into income over the assets' useful life.
- Where: Passiva, usually its own line straight after equity (often "B.").
- Search: "Sonderposten fuer Investitionszuschuesse", "Sonderposten aus Zuschuessen", "Baukostenzuschuesse", "empfangene Ertragszuschuesse", "Ertragszuschuesse".
- Fallback: if no such line exists, the company has probably deducted the grants from the asset cost instead. Record `0` with note "grants netted against assets", because this changes how comparable the equity ratio is.
- Source: IDW HFA 1/1984 (the German auditors' statement on public grants): grants may either reduce the asset cost or be shown as a Sonderposten. This is an accounting choice, which is why both cases need handling.
- **Model treatment, our choice:** the Sonderposten does **not** count as equity in the base equity ratio (conservative). The KfW/PwC study does not say how it treats grants in its 25% ratio (see Open points). Proposal: show the ratio including the Sonderposten as a sensitivity.

**4. `bank_debt` – Verbindlichkeiten gegenueber Kreditinstituten**
- Meaning: loans from banks.
- Where: Passiva, C. Verbindlichkeiten, item 2.
- Search: "Verbindlichkeiten gegenueber Kreditinstituten".
- Fallback: the table of liabilities by remaining term in the notes (Anhang, "Verbindlichkeitenspiegel", helper `h_bank_debt_maturity`). Status `calculated` only if it has to be added up there.
- Note: loans from the city or the holding ("Verbindlichkeiten gegenueber Gesellschaftern" / "verbundenen Unternehmen") are **not** bank debt. Write their amount in `note`.
- Source: HGB § 266(3) C.2.

**5. `cash` – Kassenbestand, Guthaben bei Kreditinstituten**
- Meaning: cash and bank balances.
- Where: Aktiva, B.IV.
- Search: "Kassenbestand", "Guthaben bei Kreditinstituten", "fluessige Mittel".
- Fallback: "Finanzmittelfonds am Ende der Periode" in the cash flow statement (helper `h_cash_fund_end`). Caution: this can include cash-pool balances or subtract overdrafts, so write the difference in `note`.
- Source: HGB § 266(2) B.IV; DRS 21 (German accounting standard for the cash flow statement) for the Finanzmittelfonds.

### Profit and loss account (Gewinn- und Verlustrechnung, GuV)

German companies use one of two P&L layouts: "Gesamtkostenverfahren" (GKV, nature of expense) or "Umsatzkostenverfahren" (UKV, cost of sales). The line numbers differ.

**6. `depreciation` – Abschreibungen**
- Meaning: depreciation on intangible assets and property, plant and equipment.
- Where: GKV line 7a. The UKV has no separate line.
- Search: "Abschreibungen auf immaterielle Vermoegensgegenstaende des Anlagevermoegens und Sachanlagen".
- Fallback 1: fixed-asset schedule in the notes (Anlagenspiegel), column "Abschreibungen des Geschaeftsjahres", rows for intangibles + Sachanlagen (helper `h_dep_schedule`). Fallback 2: cash flow statement line "Abschreibungen auf Gegenstaende des Anlagevermoegens" (helper `h_dep_cf`).
- Note: some Stadtwerke subtract the release of the Sonderposten from depreciation. If the report says so, write it in `note`.
- Source: HGB § 275(2) Nr. 7a; § 284(3) (fixed-asset schedule must show the year's depreciation).

**7. `interest_expense` – Zinsen und aehnliche Aufwendungen**
- Meaning: interest expense.
- Where: GKV line 13, UKV line 12.
- Search: "Zinsen und aehnliche Aufwendungen".
- Fallback: "Gezahlte Zinsen" in the cash flow statement (financing section, helper `h_interest_paid`). Status `calculated`, note "cash interest".
- Caution: this line also contains the unwinding of discount on long-term provisions (Aufzinsung, e.g. pensions), which is not bank interest. **Decided 5 Dec:** the base case uses the full line (consistent with `net_profit`). If the notes give the Aufzinsung, copy it into helper `h_interest_unwinding`. Effect: $Int_0$ and therefore $EBITDA_0$ and $e$ are slightly too high for utilities with large pension provisions (limitation, model_spec section 12).
- Source: HGB § 275(2) Nr. 13 / § 275(3) Nr. 12; § 277(5) (unwinding of discount goes into this line).

**8. `net_profit` – Jahresueberschuss / Konzernjahresueberschuss**
- Meaning: profit after tax. Group accounts: the **whole** group profit, including the minority share.
- Where: GKV line 17, UKV line 16 (group reports can number it differently; Osnabrueck: line 22).
- Search: "Jahresueberschuss", "Konzernjahresueberschuss", "Jahresfehlbetrag".
- **Trap:** do **not** take "nicht beherrschende Anteile am Konzernjahresueberschuss" (the minority owners' part only). In Osnabrueck that is the first keyword match (€49,162.70) instead of €21.5m.
- **Profit transfer agreement:** if the company has one (Ergebnisabfuehrungsvertrag), the profit is transferred *before* the Jahresueberschuss, which is then 0. Rule: `net_profit` = Jahresueberschuss + "aufgrund eines Gewinnabfuehrungsvertrags abgefuehrte Gewinne" (helper `h_profit_transferred`), status `calculated`, and the same amount goes into `transfer_to_city`. The same applies the other way round to "Ertraege aus Verlustuebernahme" (helper `h_loss_absorption_income`: subtract it, and record it as a city flow).
- Fallback: first line of the cash flow statement ("Periodenergebnis") or the statement of changes in equity.
- Source: HGB § 275(2) Nr. 17 / (3) Nr. 16; § 277(3) sentence 2 (profit transfers and loss absorption must be shown as separate lines).

### Cash flow statement (Kapitalflussrechnung)

Only **group accounts** (and capital-market companies) must include a cash flow statement. Single-entity reports of Stadtwerke often have none, so fields 10–13 need fallbacks.
Source: HGB § 297(1) (group accounts include a cash flow statement and a statement of changes in equity); § 264(1) sentence 2 (single entities: only capital-market companies).

**9. `operating_cf` – Cashflow aus der laufenden Geschaeftstaetigkeit**
- Meaning: cash generated by day-to-day business.
- Use: **dropped from extraction (5 Dec).** It is not used by the model or by any check. Kept here only so the decision is documented.

**10. `capex_ppe` – Auszahlungen fuer Investitionen in das Sachanlagevermoegen**
- Meaning: cash spent on property, plant and equipment (grids, plants, pipes).
- Where: cash flow statement, investing section.
- Search: "Auszahlungen fuer Investitionen in das Sachanlagevermoegen".
- Fallback: fixed-asset schedule, column "Zugaenge" (additions) for Sachanlagen (helper `h_additions_ppe`). Status `calculated`, note "accrual additions, not cash" (additions also include assets that were not yet paid for or were built in-house).
- Not included: investments in financial assets (Finanzanlagen) (decided 30 Nov).
- Source: DRS 21 (line item); HGB § 284(3) (additions in the fixed-asset schedule); decisions.md 30 Nov.

**11. `capex_intangible` – Auszahlungen fuer Investitionen in das immaterielle Anlagevermoegen**
- Meaning: cash spent on intangible assets (software, rights).
- Search: "Auszahlungen fuer Investitionen in das immaterielle Anlagevermoegen".
- Fallback: fixed-asset schedule, "Zugaenge" for immaterielle Vermoegensgegenstaende (helper `h_additions_intangible`). Status `calculated`.
- Source: as field 10.

**12. `grants_received` – Einzahlungen aus erhaltenen Zuschuessen**
- Meaning: grants and customer contributions (Baukostenzuschuesse) received in cash this year.
- Where: **depends on the year.** Under the old DRS 21 (Tz. 49) grants went into the **financing** section. Since DRAeS 13, public investment grants go into the **investing** section, for fiscal years starting after 31 Dec 2022. So the page finder must search **both sections**.
- Search: "Einzahlungen aus erhaltenen Zuschuessen", "Einzahlungen aus Investitionszuschuessen", "Zuwendungen", "Baukostenzuschuesse".
- Fallback: work it out from the Sonderposten: received ≈ Sonderposten end − Sonderposten start + release in the year ("Aufloesung", field 18). Status `calculated`. If the release is not shown, use only the change in the Sonderposten and note "lower bound".
- If `not_found`: the model uses $g = 5\%$ (PwC, 2025b, p. 18, grid share), status `assumed`; 20% (heat share) is run as a sensitivity.
- Source: DRS 21 Tz. 49 (old rule) and DRAeS 13 (BAnz AT 27.07.2023) (new rule); the fallback follows how IDW HFA 1/1984 describes the Sonderposten (built up when received, released over the asset's life). The formula itself is **our derivation**.
- Note: write in `note` whether the amount is public grants, customer Baukostenzuschuesse or both. KfW/PwC assume 20% grants for heat and 5% Baukostenzuschuesse for power grids (PwC, 2025b, p. 18).

**13. `owner_equity_injection` – capital paid in by the owner (city / holding)**
- Search: "Einzahlungen aus Eigenkapitalzufuehrungen", "Einstellung in die Kapitalruecklage", "Kapitalerhoehung", "Einlage".
- Where: cash flow statement (financing section) or statement of changes in equity (Eigenkapitalspiegel).
- Fallback: increase in the Kapitalruecklage between the two balance sheets (helper `h_capital_reserve`), status `calculated`. If nothing is mentioned and the equity roll-forward adds up (difference < EUR 0.5m), set `0`, status `found`, note "no injection, roll-forward checked". Otherwise `not_found` -> the model uses 0, status `assumed`, flagged.
- Source: DRS 21 (line item); HGB § 297(1) (statement of changes in equity in group accounts).

### Flows between city and Stadtwerk

**14. `transfer_to_city` – profit paid to the city / holding** (rules updated 4 Dec 2026)
- It can come in four forms. Look for all of them (the AI copies each form into its helper; `derive_fields.py` builds this field):
  a. profit transfer agreement: P&L line "aufgrund eines Gewinnabfuehrungsvertrags abgefuehrte Gewinne" (see field 8; helper `h_profit_transferred`);
  b. dividend: cash flow statement line "Auszahlungen an Gesellschafter des Mutterunternehmens (Dividenden …)" (helper `h_dividend_paid`);
  c. appropriation of profit ("Gewinnverwendung", "Ergebnisverwendung", "Verwendung des Jahresergebnisses", "Gesellschafterbeschluss") in the notes or the management report (helper `h_appropriation`);
  d. Eigenbetrieb: payment to the city budget ("Abfuehrung an den Haushalt", "Gewinnabfuehrung an die Stadt", "Verzinsung des Eigenkapitals an die Stadt / Traegerkommune"). Eigenbetriebe are excluded from the sample (sampling_method.md), so this form should not occur; kept for completeness (helper `h_appropriation`).
- Search (all forms): "Gewinnabfuehrung", "abgefuehrte Gewinne", "Ausschuettung", "Gewinnausschuettung", "Vorabausschuettung", "Dividende", "Bilanzgewinn", "Gewinnverwendung", "Ergebnisverwendung", "Abfuehrung an den Haushalt", "Eigenkapitalverzinsung".
- **Retention words** (they mean "nothing paid out", so they also settle the field; helper `h_retention_quote`): "Vortrag auf neue Rechnung", "Einstellung in die Gewinnruecklagen", "Einstellung in andere Gewinnruecklagen", "thesauriert", "verbleibt im Unternehmen".
- Not a transfer: the concession fee (Konzessionsabgabe). It is an operating expense, so leave it out.
- Fallback (equity roll-forward): transfer = equity last year + net profit + injection − equity this year. Status `calculated`. Only valid if there are no other equity movements (helper `h_equity_other_movements`).
- Timing: a dividend paid in year t usually comes from the profit of year t−1. Write this in `note`.
- **Latest year only (changed 7 Dec 2026, decision D1).** The transfer share uses only the latest year; `value_prior` of the helpers is no longer used for it. *Before:* average of two years. *Reason:* Neubrandenburg paid EUR 3.825m in 2024 (from the 2023 profit) and nothing in 2025. The old rule divided the 3.825m by the 2024 profit. Haiku had copied this prior-year amount into `h_appropriation`, Sonnet had not, so the share was 50% or 0% depending on the AI model. *Limit:* one year can be untypical, so always show the result for other shares next to it (tornado).
- **Default if nothing is found (new, 4 Dec 2026; source updated 4 Dec evening):** the model uses a transfer share of **90%** of profit, status `assumed`, flagged in the dashboard and tested at 50% and 100%. Reason: PwC's benchmarking of about 330 municipal utilities finds a median payout ratio of about 89-100% in 2013-2021, 92.4% in 2021 (PwC, 2025a, pp. 27-28); the 2017 edition finds medians of 90.0-98.7% for 2011-2015 (PwC, 2017, pp. 28-29).
- `derive_fields.py` writes the share as its own row `tau0` (rules 1-3) and the metadata row `transfer_status`: `reported` (forms a–d, or retention words), `calculated` (roll-forward), `assumed` (default, applied in `stress_model.py`). If net profit is 0 or negative the share is not defined and the default applies. Order of rules: see `docs/model_spec.md`, section 4.1.
- Source: HGB § 277(3) sentence 2 (form a); DRS 21 (form b); fallback = "clean surplus" relation (change in equity = profit − net payouts to owners): Ohlson, J. A. (1995), "Earnings, Book Values, and Dividends in Equity Valuation", *Contemporary Accounting Research* 11(2). HGB allows a few equity changes outside profit, so the relation is only approximate here.

**15. `city_loss_compensation` – losses of buses / pools covered (Querverbund)**
- Meaning: money the city pays to cover losses of public transport or swimming pools, or losses the Stadtwerk covers for the city's companies. Record the amount **and who pays whom**.
- New column `qv_direction` (5 Dec): `city_to_sw` (city pays the Stadtwerk), `sw_to_city` (the Stadtwerk covers losses of city companies), `internal` (the bus/pool division sits inside the Stadtwerk; losses are already inside net profit, no payment). The Querverbund stress run is only done for `city_to_sw`.
- Search: "Verlustausgleich", "Verlustuebernahme", "Ertraege aus Verlustuebernahme", "Aufwendungen aus Verlustuebernahme", "OePNV", "Baeder", "Querverbund", "Betrauungsakt", "Ausgleichszahlung".
- Where: often only in the text of the management report or the notes (Osnabrueck: in other operating income, explained in the text).
- Fallback: none. If `not_found`, the Querverbund stress scenario is not run for this utility.
- Source: HGB § 277(3) sentence 2 (separate line when based on a loss-absorption agreement). The 30% tax effect in the model comes from Grant Thornton (2025), already in `ASSUMPTIONS`.

### Management report (Lagebericht)

**16. `stated_equity_ratio_pct` – Eigenkapitalquote as printed**
- Use: **check only**, never a model input. Python computes equity ÷ total assets and flags a gap above 0.5 pp (plan, Session 3).
- Search: "Eigenkapitalquote".
- Also copy the company's definition if it gives one (e.g. "wirtschaftliche Eigenkapitalquote" including part of the Sonderposten). That explains most gaps.
- Source for our computed definition: equity ratio = equity ÷ total capital (standard ratio in Coenenberg/Haller/Schultze, **check page before citing**).

**17. `planned_capex_next_year` – planned investment**
- Where: forecast section of the management report ("Prognosebericht"), sometimes "Wirtschaftsplan".
- Search: "Investitionen", "Investitionsvolumen", "geplant", "Wirtschaftsplan", "Prognosebericht".
- New column `planned_capex_period_years` (5 Dec): many reports give a total over several years ("EUR 200m until 2030"). The AI copies the amount and the period text as printed (`period_text`); `derive_fields.py` works out the number of years and the yearly amount (amount / years). If the period is unclear -> `not_found`.
- Group accounts with one plan per company and no printed total (added 7 Dec 2026, D2; Ettlingen): the AI leaves the field empty and lists the parts in `note`; the sum is entered by hand in `data/extracted/corrections.csv`. Reason: the AI never calculates, and group capex must be compared with a group plan. The yearly amount is written as the derived field `planned_capex_per_year`; this is what the model uses.
- Fallback: none. Companies must comment on expected development, but no number is required. If `not_found`, the model uses the capex scenarios (1.5× / 2× / 3×).
- Source: HGB § 289(1) sentence 4 / § 315(1) (forecast in the management report); DRS 20 (forecast reporting); decisions.md 30 Nov (found fully in 0 of 4 feasibility reports).

### Notes (Anhang) – optional

**18. `grant_release` – Aufloesung des Sonderpostens** (optional, added 4 Dec 2026)
- Meaning: the part of the Sonderposten released into income this year. The model uses it as $R_0^{rep}$ (model_spec.md Tables 6-7, Eq. (11) and (15)).
- Search: "Aufloesung des Sonderpostens", "Aufloesung von Investitionszuschuessen", "Ertraege aus der Aufloesung von Sonderposten", "Aufloesung Baukostenzuschuesse".
- Where: notes on other operating income, or netted with depreciation (see field 6).
- Fallback: none in extraction. If `not_found`, the model uses S0 / L (Sonderposten / useful life).
- Source: IDW HFA 1/1984 (release over the asset's useful life); KfW/PwC long version p. 18 (release over 20 years).

## 2a. If a field is `not_found` (added 5 Dec 2026)

| # | Field | Model behaviour | Status in results |
|---|---|---|---|
| 1 | `total_assets` | Utility cannot be modelled -> replaced by the first reserve of its cluster (sampling_method.md, section 3) | - |
| 2 | `equity` | Same as 1 | - |
| 3 | `special_item_grants` | `0` with note "grants netted against assets" (field 3) | `found` / `calculated` |
| 4 | `bank_debt` | Equity ratio still runs ($OL_0$ absorbs it); bank-debt and net debt / EBITDA outputs skipped | `assumed` (outputs marked n/a) |
| 5 | `cash` | Net debt / EBITDA skipped | n/a |
| 6 | `depreciation` | Same as 1 | - |
| 7 | `interest_expense` | Same as 1 | - |
| 8 | `net_profit` | Same as 1 | - |
| 9 | `operating_cf` | Not extracted | - |
| 10 | `capex_ppe` | Same as 1 | - |
| 11 | `capex_intangible` | `0` | `assumed` |
| 12 | `grants_received` | $g = 5\%$; 20% as sensitivity | `assumed` |
| 13 | `owner_equity_injection` | $Inj_0 = 0$ | `assumed` |
| 14 | `transfer_to_city` | $\tau_0 = 90\%$ (model_spec section 4.1) | `assumed` |
| 15 | `city_loss_compensation` | Querverbund stress not run | n/a |
| 16 | `stated_equity_ratio_pct` | Check 2 skipped | n/a |
| 17 | `planned_capex_next_year` | Plan run skipped; $m$ = 1.5 / 2 / 3 only | n/a |
| 18 | `grant_release` | $R_0 = S_0 / L$ | `assumed` |

## 2b. Helper fields (only needed for fallbacks and checks; added 5 Dec 2026)

The AI copies these like core fields (both years, value + unit + page + label). They never enter the model directly.

| Helper | What to copy | Where | Used by |
|---|---|---|---|
| `h_total_passiva` | "Summe Passiva" / last line of the Passiva | Balance sheet | Check 1a |
| `h_asset_groups` | Totals of Aktiva A-E (Anlagevermoegen, Umlaufvermoegen, RAP, aktive latente Steuern, aktiver Unterschiedsbetrag) | Balance sheet | Fallback field 1 |
| `h_equity_parts` | Gezeichnetes Kapital / Kapitalanteile, Kapitalruecklage, Gewinnruecklagen, Gewinn-/Verlustvortrag, Jahresergebnis / Bilanzgewinn, minority share | Balance sheet | Fallback field 2 |
| `h_capital_reserve` | Kapitalruecklage (both years) | Balance sheet | Fallback field 13 |
| `h_provisions` | Total "B. Rueckstellungen" (or the letter used) | Balance sheet | Check 1b |
| `h_liabilities_total` | Total "Verbindlichkeiten" | Balance sheet | Check 1b |
| `h_bank_debt_maturity` | Bank-debt row of the Verbindlichkeitenspiegel | Notes | Fallback field 4 |
| `h_cash_fund_end` | "Finanzmittelfonds am Ende der Periode" | Cash flow statement | Fallback field 5 |
| `h_dep_schedule` | "Abschreibungen des Geschaeftsjahres", rows intangibles + Sachanlagen | Anlagenspiegel (notes) | Fallback field 6 |
| `h_dep_cf` | "Abschreibungen auf Gegenstaende des Anlagevermoegens" | Cash flow statement | Fallback field 6 |
| `h_interest_paid` | "Gezahlte Zinsen" | Cash flow statement | Fallback field 7 |
| `h_interest_unwinding` | Aufzinsung amount | Notes | Note on field 7 |
| `h_profit_transferred` | "Aufgrund eines Gewinnabfuehrungsvertrags abgefuehrte Gewinne" | P&L | Fields 8 and 14 (form a) |
| `h_loss_absorption_income` | "Ertraege aus Verlustuebernahme" | P&L | Field 8 |
| `h_dividend_paid` | "Auszahlungen an Gesellschafter ... (Dividenden)" | Cash flow statement | Field 14 (form b) |
| `h_appropriation` | Amount paid out + short quote (max. 2 sentences) | Notes / management report | Field 14 (forms c, d) |
| `h_retention_quote` | Quote with a retention word ("Vortrag auf neue Rechnung", ...) | Notes / management report | Field 14 (retention) |
| `h_equity_other_movements` | y / n + quote: does the Eigenkapitalspiegel show movements other than profit, payout, injection? | Statement of changes in equity | Roll-forward validity (fields 13, 14) |
| `h_additions_ppe`, `h_additions_intangible` | "Zugaenge" column, Sachanlagen / immaterielle | Anlagenspiegel (notes) | Fallback fields 10, 11 |

`derive_fields.py` works through each core field in this order: found line -> fallback from helpers -> `not_found`. The rule used is written into `note`.

## 3. Automatic checks after extraction (Python)

1. **Balance sheet adds up.**
   a. `total_assets` = `h_total_passiva` (< 0.1% gap). Source: HGB § 266.
   b. If provisions and liabilities were found: `total_assets` ≈ `equity` + `special_item_grants` + `h_provisions` + `h_liabilities_total` (gap < 2%; the rest is RAP and deferred taxes). Flag only, no stop.
2. Computed vs stated equity ratio (flag > 0.5 pp).
3. Equity roll-forward: equity last year + profit + injection − transfer ≈ equity this year (flag > EUR 0.5m). Source: clean surplus (Ohlson, 1995).
4. Unit sanity: a field more than 1,000× larger or smaller than the same field last year -> probably € vs T€ mixed up.
5. **Extraction vs hand screening (new, 5 Dec).** Compare `total_assets` and `equity / total_assets` with `candidates_worksheet_handcheck.csv`, only if the fiscal year is the same. Flag a gap > 1% (assets) or > 0.5 pp (ratio). This is an independent second check, because the screening values were copied by hand.
6. **Unusual base year (new, 7 Dec 2026, decision D2).** Flag if the base year is a loss, if profit more than doubled or halved against last year, or if capex is more than 1.5x or less than 1/1.5 of last year (only where last year is printed). Flag only: no value is changed and the model still runs. `run_model.py` shows the flag next to the result. The thresholds are **our own choice**. What to do with a flag: ask the utility for more years.

## 4. Open points for Daya (BRAIN)

- [x] **Sonderposten in the equity ratio.** Decided 4 Dec 2026: excluded in the base case (conservative), included as a sensitivity. See decisions.md.
- [ ] **Coenenberg page numbers.** Find the chapter for the simplified cash flow and the equity ratio in the library edition you use, then add the pages here.
- [x] **Interest:** decided 5 Dec: full P&L line in the base case; Aufzinsung stored in `h_interest_unwinding` and named as a limitation.
- [ ] Confirm the not_found rules in section 2a (proposed by Claude, 5 Dec).
- [ ] Look at each fallback once: does any of them feel wrong for Stadtwerke you know from work?

## 5. Sources

| Key | Source | Checked online on 3 Dec? |
|---|---|---|
| HGB | Handelsgesetzbuch, gesetze-im-internet.de: §§ 264, 264c, 265, 266, 275, 277, 284, 289, 297, 307, 315 | Checked: § 275 line numbers, § 277(3), § 284(3), § 264(1) / § 297(1). Others from knowledge, check wording |
| DRS 21 | DRSC, DRS 21 Kapitalflussrechnung | Yes (Tz. 49, grants in financing) |
| DRAeS 13 | DRSC, Aenderungsstandard Nr. 13, BAnz AT 27.07.2023 | Yes (public investment grants → investing section, FY starting after 31 Dec 2022) |
| DRS 20 | DRSC, DRS 20 Konzernlagebericht | No |
| IDW HFA 1/1984 | IDW, "Bilanzierungsfragen bei Zuwendungen, dargestellt am Beispiel finanzieller Zuwendungen der oeffentlichen Hand" | Yes, via secondary summaries (NWB, IWW); original not public |
| KfW/PwC 2025 | PwC for KfW, "Wie laesst sich die Energie- und Waermewende finanzieren?", Nov 2025 | Yes (p. 18 grant rates, p. 22 equity ratio; printed page numbers, corrected 4 Dec) |
| CHS | Coenenberg, Haller, Schultze, *Jahresabschluss und Jahresabschlussanalyse*, Schaeffer-Poeschel, 27th ed. | Book confirmed; pages **not** checked |
| Ohlson 1995 | Ohlson, J. A., "Earnings, Book Values, and Dividends in Equity Valuation", *Contemporary Accounting Research* 11(2) | From knowledge |
| Agora | Sampling rule for parent company accounts | See docs/sampling_method.md |

## References

Citation rule: (Author, year, p. x) with the page number printed in the document; laws by section; data by series code. Files: `references/` (list in `references/references.md`).

Agora Energiewende, Stiftung Klimaneutralitaet, & Dezernat Zukunft. (2025). *Investitionen in eine zukunftsfaehige Daseinsvorsorge: Von kleinen Stadtwerken bis zum Konzern - wie gelingt die Finanzierung der Energienetze?* https://www.agora-energiewende.de/publikationen/investitionen-in-eine-zukunftsfaehige-daseinsvorsorge

Coenenberg, A. G., Haller, A., & Schultze, W. (n.d.). *Jahresabschluss und Jahresabschlussanalyse* (27th ed.). Schaeffer-Poeschel. (Edition year and pages to check in the library copy.)

Deutsches Rechnungslegungs Standards Committee [DRSC]. (2012). *Deutscher Rechnungslegungs Standard Nr. 20 (DRS 20): Konzernlagebericht*. [link to add]

Deutsches Rechnungslegungs Standards Committee [DRSC]. (2014). *Deutscher Rechnungslegungs Standard Nr. 21 (DRS 21): Kapitalflussrechnung*. Bundesanzeiger. [link to add]

Deutsches Rechnungslegungs Standards Committee [DRSC]. (2023). *Deutscher Rechnungslegungs Aenderungsstandard Nr. 13 (DRAES 13)*. Bundesanzeiger, BAnz AT 27.07.2023. [link to add]

Handelsgesetzbuch [HGB] (as amended). Retrieved December 3, 2026, from https://www.gesetze-im-internet.de/hgb/

Institut der Wirtschaftspruefer [IDW]. (1984). *Stellungnahme HFA 1/1984: Bilanzierungsfragen bei Zuwendungen, dargestellt am Beispiel finanzieller Zuwendungen der oeffentlichen Hand*. IDW Verlag. (Not freely available; read via secondary summaries.)

Ohlson, J. A. (1995). Earnings, book values, and dividends in equity valuation. *Contemporary Accounting Research, 11*(2), 661-687. https://doi.org/10.1111/j.1911-3846.1995.tb00461.x

PwC. (2017). *Energieversorger und kommunaler Konzern im Finanzcheck - Belastung oder Rueckgrat?* PricewaterhouseCoopers GmbH WPG. https://www.pwc.de/de/offentliche-unternehmen/studie-evu-2017.pdf

PwC. (2025a). *Kommunale Versorger und Konzerne - finanzielle Verfassung am Scheideweg: Aktualisiertes, kennzahlenbasiertes Benchmarking 2009-2021 fuer Energieversorger und ihre kommunalen Konzerne*. PricewaterhouseCoopers GmbH WPG. https://pwc.de/de/offentliche-unternehmen/pwc-studie-finanzielle-verfassung-kommunaler-versorger-und-konzerne.pdf

PwC. (2025b). *Wie laesst sich die Energie- und Waermewende finanzieren? Finanzierungsbedarf aus Sicht der Energieversorgungsunternehmen* [Study commissioned by KfW Bankengruppe]. KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Studien-und-Materialien/Finanzierungsbedarf-Energiewende.pdf
