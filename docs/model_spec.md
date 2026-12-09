# Model specification - Stadtwerke Credit Monitor stress model

*This document was first drafted by Daya, and then improved in formatting and explanation and updated by AI after each iteration of model, input data handling, backtest prompted by Daya.*

**Goal of this document:** anyone can rebuild the model from this page alone (in Excel, R or Python) and get the same numbers. To check a rebuild, use the test cases in Section 9 (Table 17).

**Rule for the whole tool: AI reads and writes, code calculates, humans decide.**
There is no AI inside the model. AI is only used *before* it (reading figures out of the PDF reports, see `docs/data_dictionary.md`) and *after* it (optional council memo, where a code check rejects any number that is not in the model results). Every number in this model comes from deterministic code, so it can be reproduced and audited.

---

## 1. What the model answers

**Table 1: Questions of the city and how the model answers them**

| City's question | Model output (Section 7) | Technique |
|---|---|---|
| **When does our Stadtwerk hit the limit?** | Breach year: first year the equity ratio falls below 25% (warning line) and below 20% (bank covenant line) | Deterministic yearly accounting simulation (plain arithmetic) |
| How much money is missing? | Capital need: equity the city would have to add to sit exactly on the line | Same simulation |
| **How much time does each option give us before we hit the limit?** | Option table (Table 14) | Re-run the simulation with one option changed; "just enough" amounts found by bisection search |
| Which assumption matters most? | Tornado chart (Table 15) | One-at-a-time sensitivity analysis (Saltelli et al., 2008) |
| Are we better or worse than similar Stadtwerke? | Rank and median within the Agora cluster | Descriptive statistics (rank, median, min-max). No statistical test, because clusters are small |
| Can we trust the model? | Backtest error, KfW benchmark, test cases | Error measurement against reported figures |

**What "option" and "time gained" mean.** An *option* (also called a lever) is a decision the city or the Stadtwerk controls: keep the profit in the company instead of paying it to the city, inject equity, postpone part of the investment, or apply for more grants. *Time gained* is how many years later the equity ratio falls below the line because of that option.
Example (made-up utility of Section 8, $m = 3$): without action the ratio falls below 25% in 2027. If the Stadtwerk keeps all its profit instead of paying half to the city, it stays above 25% until after 2035. This option gains **at least 9 years**.

Words used below:
- **Equity ratio** (Eigenkapitalquote) $= E / A$ = equity / total assets.
- **Sonderposten** = special item for investment grants. It sits between equity and debt on the balance sheet and is released into profit over the asset's life.
- **EBITDA** = earnings before interest, taxes, depreciation and amortisation: roughly the cash the business earns before paying interest and before writing off its assets. Here we use an after-tax version (Table 7).
- **Breach** = the equity ratio falls below a line.

---

## 2. What we borrow from KfW/PwC (2025b), what we change, what is new

Main source: the PwC study commissioned by KfW (PwC, 2025b), plus its short version (Brilon & Brueggemann, 2025). File: `references/PwC_2025_Finanzierungsbedarf-Energiewende-Langfassung.pdf`.

**Table 2: The model compared with KfW/PwC (2025b)**

| Model part | KfW/PwC | This model | Label |
|---|---|---|---|
| Unit of analysis | 5 typical utility groups G1-G5, equal size (PwC, 2025b, pp. 16-17) | Each real Stadtwerk, from its own report | **Changed** (the main difference to PwC) |
| Year-by-year balance-sheet roll-forward | Yes (PwC, 2025b, p. 18) | Yes, to 2035 | Same idea |
| Investment path | Market-wide path, about EUR 14bn/yr at the start rising to a peak of about EUR 43bn/yr in 2033-34 (PwC, 2025b, p. 2; p. 15) | Utility's own capex $\times\, m$, with $m$ = 1.5, 2 or 3 (anchored to that path), or its own plan | Changed |
| Depreciation | Straight-line, 20 years (PwC, 2025b, p. 18) | Straight-line, $L = 35$ years base, 20 and 45 as sensitivity (Section 3.1) | Changed value, same method |
| Grants | 20% of heat capex, 5% of grid capex (PwC, 2025b, p. 18) | Utility's own grant rate $g$; PwC rates as fallback | Changed (data first) |
| Grant release into income | Straight-line over 20 years; release reduces internal financing (PwC, 2025b, p. 18; p. 20) | Same logic, over the asset life $L$ | **Same as PwC** |
| Internal financing | Depreciation - repayments - grant release (PwC, 2025b, p. 20, Tab. 5) | Profit + depreciation - grant release - transfer to city, Eq. (11) | Changed: profit added |
| Financing gap -> debt | Investment - internal financing = growth in debt (PwC, 2025b, p. 18; p. 20) | Same: the gap becomes new debt, Eq. (12)-(13) | **Same as PwC**; also the "pecking order" finding that new debt follows the financing deficit (Shyam-Sunder & Myers, 1999) |
| Loan repayment | Straight-line over 20 years (PwC, 2025b, p. 18) | Not modelled (~~Section 12~~ **[REVIEW: Section 10]**) | Left out on purpose |
| Minimum equity ratio | 25% = 20% covenant + 5% buffer (PwC, 2025b, p. 22, fn. 8) | Two lines: $X = 25\%$ and $X = 20\%$ | Changed: the utility's ratio is checked against both lines |
| Equity top-up to hold the line | Equity need so the ratio stays at 25% (PwC, 2025b, p. 22) | Capital need $need_t(X) = \max(0,\, X \cdot A_t - E_t)$ | Same idea |
| Profit, interest, taxes, payouts to the city | Not modelled (PwC, 2025b, p. 18) | Earnings, interest with feedback, transfer to the city, Querverbund stress; taxes only implicitly | **New** |
| Leverage (debt / EBITDA) | Only a starting value of 3.1x (PwC, 2025b, p. 18) | Net debt / EBITDA every year (bank view) | **New** |
| Stress scenarios | One middle path | Capex levels x owner policy + Querverbund stress + sensitivities | **New** |
| Peer comparison | Groups from quartiles of PwC's database (PwC, 2025b, pp. 16-17) | Agora clusters (same as the sample) | **New** |

---

## 3. Assumptions

How each assumption is justified:
**Data** = from the utility's own report.
**Source** = study, regulation or market practice.
**Sensitivity** = no good source, so we show how much results move.

The symbols are defined in Section 4 (Tables 5 to 7).

**Table 3: Assumptions, base values and tested ranges**

| Symbol | Base value | Tested range | Justified by | Source | vs PwC |
|---|---|---|---|---|---|
| Warning line $X$ | $25\%$ | - | Source | PwC (2025b, p. 22, fn. 8): 20% covenant + 5% buffer; Brilon & Brueggemann (2025, p. 1) | Same |
| Covenant line $X$ | $20\%$ | - | Source | Same footnote: typical minimum in loan contracts; PwC (2025b, p. 30): minimums of 20-25% | New (shown separately) |
| Equity definition | $S_t$ **not** counted in equity (conservative) | Counted in full: $(E_t + S_t)/A_t$ | Sensitivity | PwC (2025b, p. 18) does not say how grants are treated. Decided 4 Dec 2026 | Unknown in PwC |
| $i$ (rate on new debt) | $3.95\%$ | $3.0\%$ / $5.0\%$ | Source + sensitivity | Deutsche Bundesbank (2026), series BBIM1.M.DE.B.A2A.P.R.1.2240.EUR.N (SUD154): new loans to non-financial corporations over EUR 1m, rate fixed for over 10 years, latest value October 2026 (marked provisional by the Bundesbank; recheck after the next release). Decided 4 Dec 2026: latest value, not the 12-month average (3.65%), because rates have risen since May 2026 | New |
| Cost of existing debt | $Int_0$ stays constant | - | Simplification | Existing loans assumed refinanced at today's cost | New |
| $L$ (useful life of new investment) | $35$ years | $20$ / $45$ | Source + sensitivity | One blended life for all new investment (Section 3.1, Table 4). Power grid 30-45 years (StromNEV Anlage 1, III.2); gas pipes 45-55 years (GasNEV Anlage 1, IV); generation shorter, e.g. CHP units 10 and wind turbines 16 years (BMF, 2000, items 3.1.4-3.1.5). 35 = middle of the main grid assets; 20 = PwC (2025b, p. 18), close to a generation-heavy mix; 45 = top of the cable range, close to a pipe-heavy mix | Changed value |
| $e_{new}$ (EBITDA per euro of new assets) | $e$ (today's own value) | $0.5\,e$ / $1.5\,e$ | Data + sensitivity | Own report. New assets are assumed to earn as much per euro as today's assets. For grids this is plausible because the regulator sets the allowed return on the invested capital (Bundesnetzagentur, 2024a, 2024b). For heat and generation the return is not regulated, so the assumption is weaker there (Section 3.1) | New |
| $g$ (grant rate) | $G_0 / Capex_0$ | $g + 0.10$ (option); 20% if `assumed` | Data | Own report. Fallback if `not_found`: 5% (PwC, 2025b, p. 18, grid share), status `assumed`; the heat share of 20% is tested as a sensitivity | Changed (data first) |
| $\tau$ (transfer share) | $\tau_0$ by Section 4.1 | $0$ / $50\%$ / $90\%$ / $100\%$ | Data, else Source | Section 4.1 | New |
| $Inj$ (yearly equity injection) | $Inj_0$ (same as last year) | $0$ **[REVIEW: add "/ $2 \cdot Inj_0$", the high value used in Table 15]** | Data | Own report; 0 if `not_found` (Section 4.2) | New |
| $m$ (capex multiplier) | $2$ (central) | Plan / $1.5$ / $2$ / $3$ | Source | KfW/PwC path rises about 3x from the start to the 2033-34 peak (PwC, 2025b, p. 2; p. 15); a quarter of the Stadtwerke surveyed expect their investment to triple (BDEW & EY, 2026) | Changed |
| Querverbund tax effect | 30% of the loss: $Q = 0.70 \cdot QV_0$ | - | Source | Offsetting the losses against utility profits saves tax worth about 30% of the losses at current rates (Weichel & Welling, 2025) | New |
| Horizon $T$ | $T = 2035 - \text{base year}$ | - | Source | About 85% of the equity need falls by 2035 (PwC, 2025b, p. 22) | Shorter |
| Transfer timing | $Tr_t$ paid in the same year as $NP_t$ | - | Simplification | In reality a dividend is often paid a year later | New |

### 3.1 Useful life $L$ beyond the power grid (Daya's question, 5 Dec 2026)

**Question.** StromNEV only covers electricity grids. Stadtwerke also own gas and water pipes, heat networks, power plants, buses and pools, and some do not own the local power grid at all. Example: in Essen the power grid is run by Westnetz, an E.ON company, not by Stadtwerke Essen. Is one value of 35 years still right?

**Finding 1: unbundling does not take the grid out of the Stadtwerk group.** Under EnWG § 7(1), a grid operator that belongs to an integrated energy company must be a separate *legal entity*. The law does not require a different *owner*. Companies with fewer than 100,000 connected customers are exempt from this rule (EnWG § 7(2), the "de minimis" rule); like every grid operator, they still keep separate accounts for the grid (EnWG § 6b). So in most Stadtwerke the grid sits either inside the Stadtwerk or in a grid subsidiary (Netzgesellschaft). Because the model uses group accounts where they exist, a grid subsidiary is included in the figures.

**Finding 2: who owns the grid depends on the concession, not on unbundling.** A city grants the right to run the local grid through a concession contract, usually for up to 20 years (EnWG § 46). The concession can go to the Stadtwerk or to another operator. In Essen it went to Westnetz. In 2021 the city (through its holding EVV) and Westnetz set up a joint grid company with 50% each, and Westnetz still runs the grid (Walk, 2021). So Daya's example is correct, but the reason is the concession.

**Finding 3: the asset mix, and so the right life, differs by utility.**

**Table 4: Useful lives by asset type**

| Asset type | Useful life (years) | Source |
|---|---|---|
| Power grid: cables, overhead lines, local stations, transformers | 30-45 | StromNEV Anlage 1, III.2 |
| Power meters | 20-25 | StromNEV Anlage 1, III.2 |
| Gas pipes and house connections (PE, steel, ductile iron) | 45-55 | GasNEV Anlage 1, IV |
| Gas meters | 8-16 | GasNEV Anlage 1, V |
| CHP units (Blockheizkraftwerke) | 10 | BMF (2000), item 3.1.4 |
| Wind turbines | 16 | BMF (2000), item 3.1.5 |
| Heat networks, water pipes | no regulated table found | Open point |

**What this means for the model.** $L$ is one blended life for *all* new investment. A Stadtwerk that invests mainly in cables and pipes sits around 35-45 years; one that invests mainly in generation (CHP, wind, PV) sits around 15-20 years. The tested range 20-45 covers both ends. The choice also matters little: $L$ cancels out of cash (Section 5.3, block D) and moves the 2035 ratio of the made-up utility by only 1.2 pp (Table 15). **Decision proposed: keep $L = 35$ as base and 20 / 45 as sensitivity** (to be confirmed by Daya).

**Two side effects to keep in mind.**
1. A Stadtwerk without its own power grid earns less regulated return, so the justification for $e_{new}$ (Table 3) is weaker for it. The sensitivity range $0.5\,e$ to $1.5\,e$ covers this.
2. A data-first alternative exists but is not built (no time): the implied average life from the report = historical cost of fixed assets (Anschaffungskosten, from the asset schedule in the notes) / yearly depreciation. Listed as a next step in the report.

---

## 4. Inputs from the annual report

All inputs come from the base year (the newest report, FY2024 or FY2025), extracted by the rules in `docs/data_dictionary.md`. Units: EUR m, unless stated otherwise.

### 4.0 How to read the symbols

**Table 5: Index and notation conventions**

| Notation | Meaning | Example |
|---|---|---|
| Subscript $0$ | The **base year** = the last financial year with a published report (FY2024 or FY2025). It is *not* the current calendar year and *not* the start of a year | $G_0$ = grants received in cash **during the whole base year**, as reported |
| Subscript $t$ | Projection year $t$, with $t = 1, \dots, T$. Year $t = 1$ is the year after the base year | Base year FY2025: $t = 1$ is 2026 |
| $T$ | Number of projection years, $T = 2035 - \text{base year}$ | Base year 2025: $T = 10$ |
| $s$ | Counter over earlier years inside a sum, $s = 1, \dots, t-1$ | $\sum_{s=1}^{t-1} Capex_s$ = all investment before year $t$ |
| **Stock** (balance-sheet value) | Value at the **end** of the year (31 Dec) | $A_0, E_0, S_0, B_0, C_0$; $A_t, E_t, S_t, D_t$ |
| **Flow** (income or cash value) | Amount **during** the year (1 Jan to 31 Dec) | $Capex_0, G_0, Dep_0, Int_0, NP_0, Inj_0, Tr_0, QV_0$; $Capex_t, G_t, \dots$ |
| Symbol without subscript | A setting that stays the same in every year of one run | $m, g, L, i, e_{new}, \tau, Inj, Q, X$ |
| Subscript $0$ used in every year | A base-year value that is **frozen** and reused in every projection year | $Dep_0, Int_0, R_0, OL_0, B_0, C_0, EBITDA_0$ |

**Table 6: Inputs from the annual report**

| Symbol | Field in data dictionary | Type | Meaning |
|---|---|---|---|
| $A_0$ | `total_assets` | Stock | Total assets (Bilanzsumme) |
| $E_0$ | `equity` | Stock | Equity, including minority interests |
| $S_0$ | `special_item_grants` | Stock | Sonderposten for investment grants |
| $B_0$ | `bank_debt` | Stock | Bank debt (existing loans) |
| $C_0$ | `cash` | Stock | Cash |
| $Dep_0$ | `depreciation` | Flow | Depreciation |
| $Int_0$ | `interest_expense` | Flow | Interest expense (on the existing debt) |
| $NP_0$ | `net_profit` | Flow | Profit after tax, **before** any profit transfer (data dictionary field 8) |
| $Capex_0$ | `capex_ppe` + `capex_intangible` | Flow | Investment cash out |
| $G_0$ | `grants_received` | Flow | Grants received in cash during the base year |
| $Inj_0$ | `owner_equity_injection` | Flow | Equity paid in by the owner |
| $Tr_0$ | `transfer_to_city` | Flow | Profit paid to the city / holding |
| $QV_0$ | `city_loss_compensation` | Flow | Bus / pool losses covered by the city (Querverbund) |
| $R_0^{rep}$ | `grant_release` (optional) | Flow | Release of the Sonderposten in the base year, if the notes show it |
| $Capex^{plan}$ | `planned_capex_per_year` (built by `derive_fields.py` from `planned_capex_next_year` / `planned_capex_period_years`) | Flow | Planned capex **per year** after the base year, if reported (multi-year totals divided by the number of years) |

**Table 7: Derived base values and settings** (computed by code, never by the AI)

| Symbol | Formula | Meaning |
|---|---|---|
| $EBITDA_0$ | $NP_0 + Int_0 + Dep_0$ | Earnings before interest and depreciation, **after tax**. It includes the base-year grant release, because $NP_0$ does |
| $e$ | $EBITDA_0 / A_0$ | EBITDA per euro of assets today (a share, e.g. 0.10; not Euler's number) |
| $e_{new}$ | $e$ in the base case (Table 3) | EBITDA per euro of **new** assets financed by the company itself |
| $g$ | $G_0 / Capex_0$ | Grant rate: share of investment paid by grants (not a growth rate) |
| $OL_0$ | $A_0 - E_0 - S_0 - B_0$ | All other liabilities and provisions, held constant |
| $R_0$ | $R_0^{rep}$ if reported, else $S_0 / L$ | Yearly release of the **existing** Sonderposten; the same amount in every projection year |
| $\tau_0$ | Section 4.1 | Share of profit paid to the city in the base year |
| $ratio_0$ | $E_0 / A_0$ | Equity ratio today |
| $m$ | Set per run (Table 3) | **Capex multiplier**, a plain factor without unit (not months): $m = 2$ means every projection year invests twice the base-year amount. In the plan run, $m = Capex^{plan} / Capex_0$, kept for all years |
| $L$ | Set per run (Table 3) | Useful life of new investment, in years |
| $i$ | Set per run (Table 3) | Interest **rate** on new debt (a percentage). Not the same as $Int_t$, the interest **expense** in EUR m |
| $Inj$ | $Inj_0$, or 0 in the "no injections" run | Equity paid in by the owner in **each** projection year |
| $Q$ | $0.70 \cdot QV_0$ in the Querverbund stress, else $0$ | Yearly loss the Stadtwerk must carry itself if the city stops covering bus / pool losses, after the tax saving |
| $X$ | $0.25$ or $0.20$ | The line the equity ratio is tested against |

### 4.1 Rule for the transfer share $\tau_0$ (decided 4 Dec 2026)

The extraction works down this list and stops at the first rule that works. The rule used is stored in `transfer_status`, so the dashboard can flag assumed values.

1. **Reported:** a transfer is printed in one of the forms in data dictionary field 14 (helpers `h_profit_transferred`, `h_dividend_paid`, `h_appropriation`). $\tau_0 = Tr_0 / NP_0$, capped to $[0, 1]$. **Only the latest year counts** (changed 7 Dec 2026, decision D1; before: average of two years). *Reason:* a dividend paid in 2024 comes from the 2023 profit, so dividing it by the 2024 profit mixes two years. For Neubrandenburg this made $\tau_0$ 50% or 0%, depending on which AI model had read the report. For a dividend from the cash flow statement (form b), the latest payment is divided by the profit of the year before. Status `reported`. **If $NP_0 \le 0$, the share is not defined: go to rule 4.**
2. **Retention stated:** the report says the whole profit is carried forward or put into reserves (helper `h_retention_quote`). $\tau_0 = 0$. Status `reported`.
3. **Equity roll-forward:** $Tr_0 = E_{-1} + NP_0 + Inj_0 - E_0$, where $E_{-1}$ is equity at the end of the year before the base year; only if the statement of changes in equity shows no other movements (helper `h_equity_other_movements`). Status `calculated`.
4. **Nothing found:** $\tau_0 = 90\%$, status `assumed`, flagged in the dashboard.

Why the assumption for the transfer is 90%: PwC's benchmarking of about 330 municipal utilities finds a median payout ratio (share of profit paid to the owners) between about 89% and 100% in every year from 2013 to 2021, and 92.4% in 2021 (PwC, 2025a, pp. 27-28, Abb. 15). The earlier edition of the same benchmark, with 300 utilities, finds medians between 90.0% and 98.7% for 2011-2015 (PwC, 2017, pp. 28-29). 90% is slightly below these medians. In the sensitivity analysis $\tau$ is moved to REVIEW: 0% (full retention); the tornado in Table 15 uses 0 -> 100% and 100% (full payout).

### 4.2 Missing inputs (added 5 Dec 2026)

If an input is `not_found`, the model follows the table in `docs/data_dictionary.md`, section 2a. In short: a missing core input ($A_0$, $E_0$, $Dep_0$, $Int_0$, $NP_0$, $Capex_0$ from PPE) means the utility cannot be modelled and is replaced by its cluster reserve. Missing $B_0$ or $C_0$ only removes the debt outputs, because the equity ratio does not depend on them ($OL_0$ absorbs $B_0$). Missing $G_0$, $Inj_0$, intangible capex, $Tr_0$ or $R_0^{rep}$ are replaced by defaults (5%, 0, 0, 90%, $S_0/L$), recorded as `assumed` in `input_status` and flagged in the dashboard.

---

## 5. The model

### 5.1 Timing rules
- Year $0$ = base year (from the report). The loop runs for $t = 1, \dots, T$.
- Interest in year $t$ is charged on the new debt at the **end of year $t-1$**, i.e. on $D_{t-1}$ (no circularity). Corporate stress tests of the IMF use the same rule (Caceres et al., 2020).
- New assets start to depreciate, and new grants start to be released, in the **year after** they are added.
- Start values: $A = A_0$, $E = E_0$, $S = S_0$, $D_0 = 0$.
  - $D_t$ counts only the debt **added after the base year** ("new debt"). It starts at 0 because no new debt exists yet in the base year.
  - The **existing** bank debt $B_0$ stays on the balance sheet the whole time. Its interest is inside $Int_0$.
  - Total bank debt in year $t$ = $B_0 + D_t$. It cannot fall below zero (added 7 Dec 2026, decision D9).
  - $XC_t$ = spare cash, start value $XC_0 = 0$. Money left over once all bank debt is repaid. It earns no interest (cautious, simple).
  - $A^{op}_t$ = total assets without spare cash, start value $A^{op}_0 = A_0$.

### 5.2 The yearly loop at a glance

Run the steps in this order every year. Each step is explained in Section 5.3.

**Table 8: The 16 steps of the yearly loop**

| # | Quantity | Formula | Name |
|---|---|---|---|
| 1 | $Capex_t$ | $m \cdot Capex_0$ | Investment |
| 2 | $G_t$ | $g \cdot Capex_t$ | New grants |
| 3 | $Dep_t$ | $Dep_0 + \frac{1}{L}\sum_{s=1}^{t-1}(Capex_s - Capex_0)$ | Depreciation |
| 4 | $Rel_t$ | $\frac{1}{L}\sum_{s=1}^{t-1}(G_s - g \cdot Capex_0)$ | Release of new grants |
| 5 | $Base_t$ | $(A^{op}_{t-1} - A_0) - (S_{t-1} - S_0)$ | Self-financed asset growth |
| 6 | $EBITDA_t$ | $EBITDA_0 + e_{new} \cdot Base_t$ | EBITDA |
| 7 | $PBI_t$ | $EBITDA_t - Dep_t + Rel_t$ | Profit before interest |
| 8 | $Int_t$ | $\max(0,\; Int_0 + i \cdot D_{t-1})$ | Interest expense |
| 9 | $NP_t$ | $PBI_t - Int_t - Q$ | Profit |
| 10 | $Tr_t$ | $\tau \cdot \max(0, NP_t)$ | Transfer to the city |
| 11 | $IF_t$ | $NP_t + Dep_t - R_0 - Rel_t - Tr_t$ | Internal funds |
| 12 | $Gap_t$ | $Capex_t - G_t - IF_t - Inj$ | Funding gap |
| 13 | $D_t$, $XC_t$ | $N_t = D_{t-1} - XC_{t-1} + Gap_t$; $D_t = \max(N_t, -B_0)$; $XC_t = D_t - N_t$ | New debt (cumulative) and spare cash |
| 14 | $E_t$ | $E_{t-1} + NP_t - Tr_t + Inj$ | Equity |
| 15 | $S_t$ | $S_{t-1} + G_t - R_0 - Rel_t$ | Sonderposten |
| 16 | $A_t$ | $A^{op}_t = A^{op}_{t-1} + Capex_t - Dep_t$; $A_t = A^{op}_t + XC_t$ | Total assets |

### 5.3 The steps explained

**Block A - Investment and grants (steps 1-2)**

$$Capex_t = m \cdot Capex_0 \tag{1}$$

$$G_t = g \cdot Capex_t \tag{2}$$

Every projection year invests $m$ times the base-year amount. $m$ is a factor, not a number of months. The same $m$ is used in every year of a run (a constant level, not a ramp; Section 10). In the plan run, $m = Capex^{plan} / Capex_0$. Grants pay the same share $g$ of each year's investment as in the base year.

**Block B - Depreciation and grant release (steps 3-4)**

$$Dep_t = Dep_0 + \frac{1}{L}\sum_{s=1}^{t-1}\left(Capex_s - Capex_0\right) \tag{3}$$

$$Rel_t = \frac{1}{L}\sum_{s=1}^{t-1}\left(G_s - g \cdot Capex_0\right) \tag{4}$$

*Why only the extra investment?* The model treats the base-year level of investment, $Capex_0$, as "business as usual". Its depreciation is assumed to be already inside today's depreciation $Dep_0$, and the release of its grants already inside $R_0$. Only investment **above** that level, $Capex_s - Capex_0$, adds new depreciation, and only grants above the base level, $G_s - g \cdot Capex_0$, add a new release. Both start in the year after the investment (Section 5.1) and are spread straight-line over $L$ years (PwC, 2025b, p. 18).

*A known simplification:* when $Capex_0 > Dep_0$, the asset base grows even at $m = 1$, and strictly that growth would also add some depreciation. The model leaves it out, which makes profit and the equity ratio slightly too high (Section 10). Test T2 (Table 17) uses $Capex_0 = Dep_0$, where the issue does not arise.

**Block C - Earnings and profit (steps 5-9)**

$$Base_t = (A^{op}_{t-1} - A_0) - (S_{t-1} - S_0) \tag{5}$$

$$EBITDA_t = EBITDA_0 + e_{new} \cdot Base_t \tag{6}$$

$$PBI_t = EBITDA_t - Dep_t + Rel_t \tag{7}$$

$$Int_t = \max(0,\; Int_0 + i \cdot D_{t-1}) \tag{8}$$

$$NP_t = PBI_t - Int_t - Q \tag{9}$$

- $Base_t$ (5) is the growth of total assets since the base year, minus the growth of the Sonderposten. It is the part of the new assets that the company paid for itself (with debt or equity). Grant-funded assets are left out. The name means "earning base"; it has nothing to do with the base year. It uses end-of-last-year values, so there is no circularity. Spare cash is left out, because money in the bank account is not a new grid (D9).
- $EBITDA_t$ (6) is today's EBITDA plus $e_{new}$ for every extra euro of self-financed assets. Grant-funded assets earn nothing extra, because a regulated grid may not earn a return on capital that grants paid for.
- $PBI_t$ (7): the release $Rel_t$ offsets the depreciation of grant-funded assets, so these assets have no effect on profit. The existing release $R_0$ is **not** added here: it is already inside $EBITDA_0$ (Table 7).
- $Int_t$ (8): interest on existing debt stays at $Int_0$; new debt costs $i$. If $D_{t-1} < 0$ (the company has repaid more than it has newly borrowed), the term is negative: interest saved at the same rate. Interest expense cannot fall below zero (D9).
- $NP_t$ (9): $Q$ is 0 except in the Querverbund stress run (Table 7).

**Block D - Transfer, cash and the funding gap (steps 10-13)**

$$Tr_t = \tau \cdot \max(0, NP_t) \tag{10}$$

$$IF_t = NP_t + Dep_t - R_0 - Rel_t - Tr_t \tag{11}$$

$$Gap_t = Capex_t - G_t - IF_t - Inj \tag{12}$$

$$N_t = D_{t-1} - XC_{t-1} + Gap_t, \qquad D_t = \max(N_t,\, -B_0), \qquad XC_t = D_t - N_t \tag{13}$$

- $Tr_t$ (10): the city gets the share $\tau$ of profit; nothing is paid out of a loss.
- $IF_t$ (11) is the cash the business generates itself. Depreciation is not a cash cost, so it is added back. The grant releases $R_0$ and $Rel_t$ are income but not cash, so they are taken out (PwC, 2025b, p. 20).
- $Gap_t$ (12): what investment needs, minus grants, internal funds and the owner's injection. The gap is filled with new debt (pecking order, Table 2). A negative gap means debt is repaid.
- $D_t$ (13): new debt adds up over the years. As long as there is bank debt, $XC_t = 0$ and this is simply $D_t = D_{t-1} + Gap_t$. When all bank debt is repaid ($D_t = -B_0$), the rest becomes spare cash $XC_t$. In words: debt cannot be negative; what would be negative debt is cash. If $B_0$ was not found, it counts as 0 here.

*Why the useful life hardly matters for cash.* Putting (6), (7), (8) and (9) into (11) gives

$$IF_t = EBITDA_t - Int_t - Q - Tr_t - R_0$$

(as long as $Int_t$ is above zero). Depreciation cancels out: **the useful life $L$ changes profit, but not cash directly.** That is intended: how fast an asset is written off is an accounting choice and does not change what the asset earns (~~Section 10~~ **[REVIEW: decisions.md, 4 Dec, v1 -> v2]**). $L$ still acts a little through the size of the asset base and the grant release **[REVIEW: add: "and through the transfer: a shorter life lowers profit, so the city takes less and more cash stays in the company (when $\tau > 0$)"]**.

**Block E - Balance sheet (steps 14-16)**

$$E_t = E_{t-1} + NP_t - Tr_t + Inj \tag{14}$$

$$S_t = S_{t-1} + G_t - R_0 - Rel_t \tag{15}$$

$$A^{op}_t = A^{op}_{t-1} + Capex_t - Dep_t, \qquad A_t = A^{op}_t + XC_t \tag{16}$$

Equity grows by the profit kept in the company plus the injection. The Sonderposten grows by new grants and shrinks by both releases. Assets grow by investment and shrink by depreciation. Spare cash is added on top.

**Block F - Why the balance sheet always adds up**

$$A_t = E_t + S_t + (B_0 + D_t) + OL_0 \tag{17}$$

Proof: summing the yearly changes from (13)-(15) and using (11),
$\Delta E_t + \Delta S_t + \Delta N_t = (NP_t - Tr_t + Inj) + (G_t - R_0 - Rel_t) + (Capex_t - G_t - IF_t - Inj) = Capex_t - Dep_t = \Delta A^{op}_t$ by (16), where $\Delta N_t = Gap_t$ is the change in new debt minus spare cash. Spare cash $XC_t$ then stands on both sides: in $A_t$ and in $D_t = N_t + XC_t$. If a rebuild fails this check, a step is wrong (test T1).

### 5.4 Results computed each year

**Table 9: Yearly outputs**

| Output | Formula |
|---|---|
| Equity ratio (base) | $ratio_t = E_t / A_t$ |
| Equity ratio incl. Sonderposten (sensitivity) | $ratio^{S}_t = (E_t + S_t) / A_t$ |
| Capital need for line $X$ | $need_t(X) = \max(0,\; X \cdot A_t - E_t)$ |
| Bank debt | $B_0 + D_t$ |
| Net debt / EBITDA | $\dfrac{B_0 + D_t - C_0 - XC_t}{EBITDA_t}$ |
| Balance-sheet check | $A_t - (E_t + S_t + B_0 + D_t + OL_0) = 0$ (rounding only), Eq. (17) |

### 5.5 Breach year

For each line $X$ = 0.25 and $X$ = 0.20:

$$\text{breach year}(X) = \min\{\, t : ratio_t < X \,\} \quad \text{if } ratio_0 \ge X \tag{18}$$

**[REVIEW: $t$ is a year counter (1, 2, ...). Add one line: breach year = base year + $t$]**

- **$ratio_0 \ge X$:** breach year by Eq. (18). If there is none: "no breach by 2035". Years of headroom = breach year - base year.
- **$ratio_0 < X$ (already below):** show "already below, EUR $need_0(X)$ needed today", then the recovery year = first year with $ratio_t \ge X$, or "not by 2035".
- Always also show the **lowest ratio** $\min_t ratio_t$ and its year, because a ratio can dip and recover.

---

## 6. Runs

**Table 10: Model runs**

| Run | What changes | Answers |
|---|---|---|
| **Scenario grid** | $m \in$ {plan if reported, 1.5, 2, 3} x owner policy {status quo ($\tau_0$, $Inj_0$); full retention ($\tau = 0$, $Inj_0$); no injections ($\tau_0$, $Inj = 0$)} = up to 12 runs | Heatmap: utility x scenario, colour = breach year |
| **Central case** | $m = 2$, status quo | Headline numbers |
| **Option table** | One option at a time on a case that breaches: the central case if it breaches 25% (or starts below it), else $m = 3$ status quo. Options: keep all profit ($\tau = 0$); $Inj + 0.01 \cdot A_0$ per year (same relative size as Table 14: EUR 1m on EUR 100m; our choice, confirmed 9 Dec); $m$ one step lower on the ladder 1 / 1.5 / 2 / 3; $g + 0.10$ | "How much time does each option give us?" |
| **Solve-for** | On the option-table case: bisection for the smallest $Inj$ that keeps $ratio_t \ge X$ in every year; largest $\tau$ that does the same; for $X$ = 25% and 20% | "What does it cost to stay safe?" |
| **Sensitivity (tornado)** | Central case, one assumption at a time to its low and high value (Table 3) and the equity definition | Which assumption drives the result |
| **Backtest** | Start from the prior-year column, feed the actual base-year $Capex$, $G$ and $Inj$, predict the base year. **Only for utilities where every core field is available for the prior year** (usually those with a cash flow statement); the number of utilities is reported. The result is official set 3 utilities; extended set 11 utilities (`docs/backtest.md`). Average error 1.9 pp vs 2.7 pp for a naive forecast (ratio stays as last year); the model is better in 7 of 11, and ties on the official 3 (2.8 vs 2.8 pp) | Model error in pp, split into profit error and asset error |
| **Plan-profit case** | Scenario grid again, with $NP_0$ replaced by the profit the company plans for next year; everything else as reported. Only for utilities in `data/extracted/plan_profit.csv` (now: Neubrandenburg). Shown next to the official result, never instead of it | "What if the base year was unusually good?" |
| **KfW benchmark** | Start values of one KfW group (e.g. G3: 32% equity ratio; PwC, 2025b, p. 17) with the KfW path and PwC settings ($L = 20$, no profit) | Does the model reproduce KfW's equity need (PwC, 2025b, p. 24, Tab. 7: G3 = 10% of investment by 2035)? **failed, G3 = 4.8% instead of 10%; market EUR 28bn instead of 40bn (`docs/kfw_benchmark.md`) |
| **Peer benchmark** | Same scenario for every sampled utility, grouped by Agora cluster | "Better or worse than peers" |


### 6.1 Agora clusters for the peer benchmark

Same rule as the sample (`code/1_sampling/sample_stadtwerke.py`, function `classify`), with the thresholds of Agora Energiewende et al. (2025, Abb. 10), applied to the base-year report:

**Table 11: Agora clusters**

| Total assets $A_0$ | Extra rule | Cluster |
|---|---|---|
| > EUR 500m | majority public / private owner | public energy group / private energy group (out of scope) |
| EUR 50-500m | >= 15 municipalities served | medium regional operator |
| EUR 50-500m | < 15 municipalities | medium-sized Stadtwerk |
| < EUR 50m | $ratio_0 < 20\%$ | small highly indebted |
| < EUR 50m | $ratio_0 > 75\%$ | small wealthy |
| < EUR 50m | otherwise | small classic |

Peer outputs per utility: its value, the cluster median, the cluster min-max and its rank, for (a) $ratio_0$, (b) $ratio_T$ in the central case, (c) years of headroom to $X = 20\%$, (d) $need_T(0.25) / A_T$.
Caveat: the current sample (14 utilities, 5 Dec 2026) has 7 medium-sized, 4 small classic, 1 medium regional and 2 small wealthy utilities. EEV (r37, small wealthy) is left out of the stress test (decision D3, 7 Dec 2026: one pipeline, almost no capex), so 13 utilities can get a result and small wealthy has 1 member. For a cluster with one member only the comparison with the whole sample is meaningful. This is a comparison, not a statistical test.

**Which cluster counts:** the cluster from `data/sampling/sample_final.csv` is used, because it was fixed before extraction. If the extracted $A_0$ or $ratio_0$ would put a utility into a different cluster (e.g. a newer fiscal year), the dashboard shows a flag, but the utility stays in its sample cluster.

---

## 7. Outputs: what they are and what they mean

**Table 12: Outputs and their meaning for the city**

| Output | Number | What it means for the city | Technique |
|---|---|---|---|
| Breach year 25% | Year, or "already below" + recovery year | The year the city should **plan to act**: lenders start to look closely. Not a default date: owners usually stand behind their municipal companies (the "soft budget constraint", Kornai, 1986) | Simulation |
| Breach year 20% | Year | The year a typical loan covenant could be broken and the bank can renegotiate | Simulation |
| Capital need 2030 / 2035 | $need_t(0.25)$ and $need_t(0.20)$, EUR m | How much equity or equity-like money the city would need to provide | Simulation |
| Lowest ratio + year | $\min_t ratio_t$,% and year | The worst point on the path | Simulation |
| Net debt / EBITDA | x | The bank's second test. It can bite before the equity ratio does | Simulation |
| Option table | Years gained and EUR saved per option | Which choice helps most, ranked | Re-runs |
| Minimum injection / maximum transfer | $Inj$ in EUR m per year, $\tau$ in% | The "price" of staying above the line | Bisection |
| Tornado | pp change per assumption | Where the result is fragile; which input to check first | Sensitivity analysis |
| Peer position | Rank and median in cluster | Whether a weak result is specific to this utility or typical for its type | Descriptive statistics |

**Conservative evaluation:** if no breach happens before 2035, "years gained" can only be shown as "at least n years". Write ">= n", never an exact number.

### 7.1 Output format, shown on the made-up utility of Section 8

These numbers only show what the outputs look like. The tables below use the made-up utility of Section 8, not Neubrandenburg (r05; decision D7, 7 Dec 2026). Its real results are in `results/model/r05.json` after the model run.

Today: $ratio_0 = 30.0\%$. Settings: Section 8.

**Table 13: Scenario results for the made-up utility**

| Scenario | Ratio 2030 | Ratio 2035 | 25% line | 20% line | $need_{2035}(0.25)$ | Net debt/EBITDA 2035 |
|---|---|---|---|---|---|---|
| $m = 1.5$, status quo | 30.3% | 34.3% | no breach | no breach | 0 | 4.6x |
| **$m = 2$, status quo (central)** | 26.6% | 29.2% | no breach | no breach | 0 | 5.6x |
| $m = 2$, full retention | 33.2% | 43.6% | no breach | no breach | 0 | 3.9x |
| $m = 2$, no injections | 23.5% | 24.6% | **2028** | no breach | 0.9 | 6.1x |
| $m = 3$, status quo | 21.5% | 23.2% | **2027** | no breach | 5.9 | 6.7x |
| $m = 3$, no injections | 19.1% | 19.8% | **2027** | **2029** | 16.8 | 7.1x |

### 7.2 Option table (made-up utility, $m = 3$, status quo: 25% line hit in 2027)

**Table 14: Option table for the made-up utility**

| Option | 25% breach | Time gained | $need_{2035}(0.25)$ |
|---|---|---|---|
| None | 2027 | - | 5.9 |
| Keep all profit ($\tau$: 50% -> 0) | none by 2035 | >= 9 years | 0 |
| City injects EUR 1m/yr more ($Inj$: 1 -> 2) | 2028 | 1 year | 0 (recovers) |
| Capex $m$: 3 -> 2 | none by 2035 | >= 9 years | 0 |
| Grants $g + 0.10$ | 2027 | 0 | 8.6 |

Solve-for: an injection of about EUR 2.55m a year (instead of 1m) keeps $ratio_t \ge 25\%$ in every year; or the city may take at most about $\tau = 13.5\%$ of the profit.

**Why more grants make the ratio worse here:** a grant pays for assets, so total assets grow, but the grant goes into the Sonderposten, which the base case does not count as equity. And grant-funded assets earn nothing extra (Eq. (5)-(6)). So under the conservative definition, grants lower the equity ratio even though they reduce debt. With the Sonderposten counted as equity, they help. **Grants must therefore be judged on debt and net debt/EBITDA, and on $ratio^S_t$, not on the base ratio alone.** The dashboard shows both ratios for this option.

### 7.3 Tornado (made-up utility, central case, $ratio_{2035} = 29.2\%$)

**Table 15: Tornado for the made-up utility**

| Assumption | Low -> high | Ratio 2035 | Swing |
|---|---|---|---|
| Transfer share $\tau$ | 0 -> 100% | 43.6% -> 16.9% | 26.7 pp |
| EBITDA per euro of new assets $e_{new}$ | $0.5\,e$ -> $1.5\,e$ | 22.9% -> 35.6% | 12.6 pp |
| Capex multiplier $m$ | 1.5 -> 3 | 34.3% -> 23.2% | 11.1 pp |
| Sonderposten in equity | no -> yes | 29.2% -> 40.1% | 10.9 pp |
| Injection $Inj$ | 0 -> 2 | 24.6% -> 33.9% | 9.2 pp |
| Interest rate $i$ | 3% -> 5% | 30.1% -> 28.3% | 1.9 pp |
| Useful life $L$ | 20 -> 45 years | 28.3% -> 29.5% | 1.2 pp |

How to read it: for this made-up utility, **what the city takes out ($\tau$) and what new assets earn ($e_{new}$) matter most**; the interest rate and the useful life matter little. Real utilities will differ; the tornado is run for each one.

---

## 8. Worked example: made-up utility ("Musterstadtwerk"), central case

The worked example uses a made-up utility with round numbers that are easy to check by hand. It is also test case T3. The 3-year hand calculation for the demo utility (Neubrandenburg, D7) is done separately in Excel.

Base year FY2025 (EUR m): $A_0 = 100$, $E_0 = 30$, $S_0 = 10$, $B_0 = 40$, $C_0 = 5$, $Dep_0 = 5$, $Int_0 = 2$, $NP_0 = 3$, $Capex_0 = 10$, $G_0 = 1$, $Inj_0 = 1$, $\tau_0 = 50\%$.
Settings: $m = 2$, $L = 35$, $i = 3.95\%$, $e_{new} = e$, $Q = 0$.

Derived: $EBITDA_0 = 3 + 2 + 5 = 10$; $e = 10 / 100 = 0.10$; $g = 1 / 10 = 0.10$; $OL_0 = 100 - 30 - 10 - 40 = 20$; $R_0 = 10 / 35 = 0.2857$; $ratio_0 = 30\%$.

**Table 16: Worked example, year 1 (2026, $t = 1$)**

| Step | Calculation | Result |
|---|---|---|
| (1) $Capex_1$ | $2 \times 10$ | 20.0000 |
| (2) $G_1$ | $0.10 \times 20$ | 2.0000 |
| (3) $Dep_1$ | $5 + 0$ (no extra capex yet) | 5.0000 |
| (4) $Rel_1$ | $0$ (no extra grants yet) | 0.0000 |
| (5) $Base_1$ | $(100 - 100) - (10 - 10)$ | 0.0000 |
| (6) $EBITDA_1$ | $10 + 0.10 \times 0$ | 10.0000 |
| (7) $PBI_1$ | $10 - 5 + 0$ | 5.0000 |
| (8) $Int_1$ | $2 + 0.0395 \times 0$ | 2.0000 |
| (9) $NP_1$ | $5 - 2$ | 3.0000 |
| (10) $Tr_1$ | $0.5 \times 3$ | 1.5000 |
| (11) $IF_1$ | $3 + 5 - 0.2857 - 0 - 1.5$ | 6.2143 |
| (12) $Gap_1$ | $20 - 2 - 6.2143 - 1$ | 10.7857 |
| (13) $D_1$ | $0 + 10.7857$ | 10.7857 |
| (14) $E_1$ | $30 + 3 - 1.5 + 1$ | 32.5000 |
| (15) $S_1$ | $10 + 2 - 0.2857 - 0$ | 11.7143 |
| (16) $A_1$ | $100 + 20 - 5$ | 115.0000 |
| $ratio_1$ | $32.5 / 115$ | **28.26%** |
| $ratio^S_1$ | $(32.5 + 11.7143) / 115$ | 38.45% |
| Check (17) | $115 - (32.5 + 11.7143 + 40 + 10.7857 + 20)$ | 0.0000 |

**Year 2 (2027, $t = 2$)**, to check the timing rules:
$Dep_2 = 5 + (20 - 10)/35 = 5.2857$; $Rel_2 = (2 - 1)/35 = 0.0286$; $Base_2 = (115 - 100) - (11.7143 - 10) = 13.2857$; $EBITDA_2 = 10 + 0.10 \times 13.2857 = 11.3286$; $PBI_2 = 11.3286 - 5.2857 + 0.0286 = 6.0714$; $Int_2 = 2 + 0.0395 \times 10.7857 = 2.4260$; $NP_2 = 3.6454$; $Tr_2 = 1.8227$; $IF_2 = 6.7941$; $Gap_2 = 10.2059$; $E_2 = 35.3227$; $S_2 = 13.4000$; $A_2 = 129.7143$; $ratio_2 =$ **27.23%**.

**Year 3 (2028, $t = 3$):** $ratio_3 =$ **26.69%**.

---

## 9. Test cases for anyone rebuilding the model

**Table 17: Test cases**

| # | Test | Input | Expected |
|---|---|---|---|
| T1 | Balance sheet adds up, Eq. (17) | Any run | $\lvert A_t - (E_t + S_t + B_0 + D_t + OL_0)\rvert < 10^{-6}$ every year |
| T2 | Steady state | $A_0 = 100$, $E_0 = 30$, $S_0 = 0$, $B_0 = 40$, $Dep_0 = Capex_0 = 5$, $G_0 = 0$, $Int_0 = 2$, $NP_0 = 3$, $\tau = 100\%$, $Inj = 0$, $R_0 = 0$, $m = 1$ | $ratio_t$ stays exactly 30.0% and $D_t = 0$ in every year |
| T3 | Hand case | Section 8 | $ratio_t$ = 28.26% (2026), 27.23% (2027), 26.69% (2028) |
| T4 | Direction checks | Raise $i$, $\tau$, $m$ or $Q$ / raise $Inj$ or $e_{new}$ | $ratio_{2035}$ falls / rises |
| T5 | Useful life goes the right way | Section 8 utility, central case, $L = 20$ vs $L = 45$ | $ratio_{2035}$ is higher with the longer life: 28.3% vs 29.5% (in v1 it was the other way round) |
| T7 | No negative debt (added 7 Dec 2026, D9) | $A_0 = 100$, $E_0 = 80$, $S_0 = 0$, $B_0$ = 0 / 5 / not found, $Dep_0 = 8$, $Int_0 = 0.1$, $NP_0 = 5$, $Capex_0 = 2$, $\tau = 0$, $Inj = 0$, $R_0 = 0$, $m = 1$ | $B_0 + D_t \ge 0$, $Int_t \ge 0$ and $ratio_t \le 100\%$ every year; $XC_t > 0$ in 2035 |
| T6 | Legacy check (history only) | v1 formulation, $i = 4.5\%$, no grant release | Reproduces the old `stress_model.py` exactly (checked 4 Dec 2026 on development data: difference 0.0) |

## 10. Simplifications and limits

- **Taxes:** not modelled separately. $EBITDA_0$ is built from profit *after* tax, so new earnings are implicitly taxed at today's average rate. The Querverbund tax effect (30%) is the only explicit tax item.
- **Loan repayment:** left out. Repaid loans are refinanced, so repayment changes neither equity nor total assets, and the equity ratio is unaffected. It matters for the cash the bank expects (debt service), which this model does not test.
- **Other liabilities and provisions** ($OL_0$) and today's **cash** ($C_0$) stay constant. Spare cash $XC_t$ only appears once all bank debt is repaid, and it earns nothing (D9).
- **Interest rate:** one market rate for all utilities (3.95%, October 2026). It does not rise as a utility's ratio falls, although weaker borrowers pay more; some Stadtwerke borrow more cheaply with city guarantees or promotional loans. The rate excludes fees.
- **Interest includes the Aufzinsung** of long-term provisions (data dictionary field 7). For utilities with large pension provisions, $Int_0$, $EBITDA_0$ and $e$ are slightly too high, so new assets look somewhat more profitable than they are.
- **Capex** is a constant multiple $m$ from year 1. The real KfW path ramps up to 2033-34 and then falls.
- **Base-level investment adds no depreciation** (Block B): when $Capex_0 > Dep_0$, profit and the equity ratio are slightly too high.
- **Earnings on new assets** ($e_{new}$) are among the most sensitive inputs and the least observed. The regulated-return argument only holds for grids, not for heat or generation (Section 3.1).
- **Transfer** is paid in the same year as the profit.
- **Grants** lower the base equity ratio (Section 7.2); judge them on debt and on $ratio^S_t$.
- **Accounts:** HGB only, group accounts where they exist. Sonderposten treatment differs between utilities (some net grants against assets), so their equity ratios are not fully comparable.
- **Useful life:** one blended value $L$ for all new investment. Grid lives come from regulation (StromNEV, GasNEV), generation lives from the tax tables; HGB book lives can differ, and no source was found for heat networks and water pipes (Section 3.1).
- **Grid ownership differs:** some Stadtwerke do not own the local power grid because the concession went to another operator (e.g. Essen, Section 3.1). Their asset mix and earnings differ from grid-owning peers.
- **Breach is not default.** The city usually stands behind its utility. The model shows when the city has to act, not when the utility fails.
- **Peer groups are small** (two clusters with one member, because EEV is left out, D3).
- **One base year:** all inputs are frozen at one year. An unusually bad **or good** year drives the result. Decision D2 (7 Dec 2026): flagged next to the result (check 6), not adjusted. Example: Neubrandenburg earned EUR 7.3m in 2025, EUR 0.15m in 2024, and plans EUR 3.0m for 2026 and 2.5m for 2027 (annual report 2025, pp. 26, 29). With the 2026 plan profit instead of the 2025 profit, the central case breaches 25% in 2030 instead of never.
- **Backtest (D8):** ne year only. Official set 3 utilities, extended set 11 (`docs/backtest.md`). Average error 1.9 pp, against 2.7 pp for a naive forecast that keeps last year's ratio; the model is better in 7 of 11 and ties on the official 3. Largest error: Gunzenhausen, -5.7 pp, because its cash fell by EUR 3.9m and the model keeps cash constant. In year 1 the model simply repeats last year's profit, and the feedbacks (interest on new debt, extra depreciation, earnings on new assets) do not act yet. So it tests the bookkeeping, not the path to 2035.
- **KfW benchmark failed.** With PwC's inputs the model finds an equity need of 4.8% of investment for group G3 instead of PwC's 10%, and EUR 28bn instead of 40bn for the whole market (`docs/kfw_benchmark.md`). If PwC is closer to the truth, the model's breach years come too late.
- **Owner injection repeated every year.** The status quo assumes last year's injection $Inj_0$ in every year to 2035. If it was a one-off, the status quo is too kind; the "no injections" run shows the result without it.
- **Net debt / EBITDA has no warning line.** It is shown for information only; no threshold is tested.
- **Querverbund stress never ran.** No sampled utility has `qv_direction` = `city_to_sw` (D11).

---

## References

Agora Energiewende, Stiftung Klimaneutralitaet, & Dezernat Zukunft. (2025). *Investitionen in eine zukunftsfaehige Daseinsvorsorge: Von kleinen Stadtwerken bis zum Konzern - wie gelingt die Finanzierung der Energienetze?* https://www.agora-energiewende.de/publikationen/investitionen-in-eine-zukunftsfaehige-daseinsvorsorge

BDEW Bundesverband der Energie- und Wasserwirtschaft, & EY. (2026). *Stadtwerkestudie 2026: Finanzierung der Energiewende-Infrastruktur - Herausforderungen und Loesungsansaetze*. https://www.ey.com/content/dam/ey-unified-site/ey-com/de-de/campaigns/stadtwerkestudie/documents/ey-bdew-stadtwerkestudie-2026.pdf

Brilon, S., & Brueggemann, A. (2025, November 10). *Finanzierungsbedarf fuer die regionale Energie- und Waermewende aus Sicht der Energieversorgungsunternehmen* (KfW Research Fokus Volkswirtschaft Nr. 519). KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Fokus-Volkswirtschaft/Fokus-2025/Fokus-Nr.-519-November-2025-Finanzierungsbedarf-Energiewende.pdf

Bundesministerium der Finanzen [BMF]. (2000). *AfA-Tabelle fuer die allgemein verwendbaren Anlagegueter ("AfA-Tabelle AV")* (BStBl I 2000, S. 1532). ~~[link to add; checked via a copy of the table on 5 Dec 2026]~~ **[REVIEW: replace with https://www.bundesfinanzministerium.de/Web/DE/Themen/Steuern/Steuerverwaltungu-Steuerrecht/Betriebspruefung/AfA_Tabellen/afa_tabellen.html]**

Bundesnetzagentur. (2024a). *Festlegung von Regelungen fuer die Bestimmung des kalkulatorischen Eigenkapitalzinssatzes fuer Neuanlagen im Kapitalkostenaufschlag* (BK4-23-002, decision of 17 January 2024). https://www.bundesnetzagentur.de/DE/Beschlusskammern/1_GZ/BK4-GZ/2023/BK4-23-0002/BK4-23-0002_Festlegung_DL_BF.pdf

Bundesnetzagentur. (2024b, January 24). *Festlegung zur Eigenkapitalverzinsung von Neuanlagen im Strom- und Gasbereich* [Press release]. https://www.bundesnetzagentur.de/SharedDocs/Pressemitteilungen/DE/2024/20240124_EKZins.html

Caceres, C., Cerdeiro, D. A., Pan, D., & Tambunlertchai, S. (2020). *Stress testing U.S. leveraged corporates in a COVID-19 world* (IMF Working Paper No. 20/238). International Monetary Fund. ~~[link to add]~~ **[REVIEW: replace with https://doi.org/10.5089/9781513561134.001]**

Deutsche Bundesbank. (2026). *Effective interest rates of German banks / New business / Loans to non-financial corporations over EUR 1 million with an initial rate fixation of over 10 years* (Series BBIM1.M.DE.B.A2A.P.R.1.2240.EUR.N, SUD154) [Data set]. Retrieved December 4, 2026, from https://statistiken.bundesbank.de/statistiken-en/timeseries/BBIM1/M.DE.B.A2A.P.R.1.2240.EUR.N

Energiewirtschaftsgesetz [EnWG], §§ 6b, 7, 46 (2005, as amended). Retrieved December 5, 2026, from https://www.gesetze-im-internet.de/enwg_2005/__7.html

Gasnetzentgeltverordnung [GasNEV], Anlage 1: Betriebsgewoehnliche Nutzungsdauern von Anlageguetern in der Gasversorgung (2005, BGBl. I S. 2207-2208, as amended). Retrieved December 5, 2026, from https://www.gesetze-im-internet.de/gasnev/anlage_1.html

Kornai, J. (1986). The soft budget constraint. *Kyklos, 39*(1), 3-30. https://doi.org/10.1111/j.1467-6435.1986.tb01252.x

PwC. (2025a). *Kommunale Versorger und Konzerne - finanzielle Verfassung am Scheideweg: Aktualisiertes, kennzahlenbasiertes Benchmarking 2009-2021 fuer Energieversorger und ihre kommunalen Konzerne*. PricewaterhouseCoopers GmbH WPG. https://pwc.de/de/offentliche-unternehmen/pwc-studie-finanzielle-verfassung-kommunaler-versorger-und-konzerne.pdf

PwC. (2017). *Energieversorger und kommunaler Konzern im Finanzcheck - Belastung oder Rueckgrat?* PricewaterhouseCoopers GmbH WPG. https://www.pwc.de/de/offentliche-unternehmen/studie-evu-2017.pdf

PwC. (2025b). *Wie laesst sich die Energie- und Waermewende finanzieren? Finanzierungsbedarf aus Sicht der Energieversorgungsunternehmen* [Study commissioned by KfW Bankengruppe]. KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Studien-und-Materialien/Finanzierungsbedarf-Energiewende.pdf

Saltelli, A., Ratto, M., Andres, T., Campolongo, F., Cariboni, J., Gatelli, D., Saisana, M., & Tarantola, S. (2008). *Global sensitivity analysis: The primer*. Wiley. https://doi.org/10.1002/9780470725184

Shyam-Sunder, L., & Myers, S. C. (1999). Testing static tradeoff against pecking order models of capital structure. *Journal of Financial Economics, 51*(2), 219-244. https://doi.org/10.1016/S0304-405X(98)00051-8

Stromnetzentgeltverordnung [StromNEV], Anlage 1: Betriebsgewoehnliche Nutzungsdauern (2005, BGBl. I S. 2236-2237, as amended). Retrieved December 4, 2026, from https://www.gesetze-im-internet.de/stromnev/anlage_1.html

Walk, J. (2021, October 5). Essen und Westenergie gruenden Netzgesellschaft. *ZfK - Zeitung fuer kommunale Wirtschaft*. https://www.zfk.de/unternehmen/nachrichten/essen-und-westenergie-gruenden-netzgesellschaft

Weichel, M., & Welling, P. (2025, September 2). *Glasfaser - die zukuenftige Cashcow im steuerlichen Querverbund?* Grant Thornton. https://www.grantthornton.de/themen/2025/glasfaser-die-zukuenftige-cashcow-im-steuerlichen-querverbund/
