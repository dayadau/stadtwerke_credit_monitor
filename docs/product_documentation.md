# Stadtwerke Credit Monitor - Product documentation

This document outlines the problem and customer gap, existing tools and studies and how does the Stadtwerke Credit Monitor address these gaps. Building on these, this document also serves as a central point that demonstrate the customer journey using the tool, its potential business model, testing and result out of the sampling test. 
For more deep dive into the stress model, it was documented in `docs/model_spec.md`; technical detail is in `README.md` and how AI was used to support the building of the product in a 5-page reports PDF `final_product.md`. The tool dashboard can be seen by opening `dashboard_v3.html`.

## 1. The problem and the customer

Getting to work in energy industry has its perk of get sneak peek into such a niche and important sector. The world has been changing since the introducing of AI, political shifts; energy industry also got hit by its the most with its own challenges. Renewable energy, updating of grids and especially the unbundling of grid connectors and energy producers have required energy companies to focus on investing, as well as Stadtwerke. They have to invest much more in the coming years: 9 of 10 surveyed Stadtwerke expect investment clearly above today's level, and a quarter expect an increase of more than 200% (BDEW & EY, 2026, p. 5). From the study conducted for KfW (PwC, 2025b, p. 1), internal financing can only cover roughly 25%, with an additional 10% from grants and subsidies, leaving a 65% gap that must be secured from either new equity or new debt. PwC estimates that the sector needs about EUR 40bn of new equity by 2035 and 47bn by 2045 (PwC, 2025b, p. 3). However, external debt financing generally requires the debtor to keep enough of equity in the ratio of its total assets. 

This equity would normally come from the owner, which for the majority of Stadtwerke is the city it provides service to. However, cities are not similar to giant conglomerates. Municipal budgets had a record deficit of EUR 31.9bn in 2025 (Destatis, 2026), and many cities can hardly do without the profit of their Stadtwerk, let alone pooling in more equity (Brilon & Brueggemann, 2025, p. 4). Taking almost all the profit is normal: in PwC's benchmark of about 330 municipal utilities, the median payout to the owners was between about 89% and 100% in every year from 2013 to 2021 (PwC, 2025a, pp. 27-28).

The customer of the Stadtwerke Credit Monitor is therefore the city as owner: when the budget is set, the offices prepare how much profit the city will take out of its Stadtwerk and consider whether to put new equity in, based on how it is reflected on the monitoring dashboard. The city is on both sides of this decision: the budget needs the money now, but the Stadtwerk needs equity to keep borrowing later. The tool shows the time horizon of 10 years (2026 to 2035).

To measure what is considered as "enough equity", the tool uses the equity ratio (equity divided by total assets) so the share of the company financed by the owner. Banks often ask for between 20% of the principal loan amount; the base study from PwC did take 25% (PwC, 2025b, p. 22, fn. 8). Both of the equity ratios are assumptions, not legal limits. Falling below them does not mean the Stadtwerk goes bankrupt, because the city usually stands behind it, but it is an alarm call for action.

The caveat that has been discussed in the limitation section of 5 pages report: the evidence for the problem comes from studies, a survey and official statistics without city finance treasure interview. 

## 2. What exists and where the gap is

The main study and recently study if from PwC on behalf of KfW (PwC, 2025). It posed the question of how much the whole sector will need in the future. They divided the market into 5 groups (pp. 16-17), did a rolling balance sheet forward year on year and derived the equity needed to stay at 25%. I took the year-on-year logic and 25% threshold for my model. However, the study is addressing the sector on average by group and can't answer individual cases. For a market estimate, this is fine, but the profit transfer is exactly what the city decides.

When building the model specification, I see the need of knowing how each Stadtwerk is doing compared to its peer; therefore I decided to adding peer classification. Agora Energiewende et al. (2025) provide it: they sort 872 utilities into 7 types (Abb. 10, p. 24). I used these types to draw my sample, but their results are per type, not per company. On the side of similar commercial tools: there are DKB and BDO. DKB compares a Stadtwerk with more than 400 others, free for its customers (DKB, 2026); an older version of the page also mentions a forecast based on the business plan (DKB, n.d.). BDO has a database of more than 900 utilities built from public accounts, with a first report for free (BDO, 2026). Both are not public, show the client against the median and quartiles of others, and do not mention profit-transfer scenarios based on public information I could find. 

So the gap backed for the tool is there is currently limited public accessing tool that shows individual case and testing different profit transfer scenario. The claim is limited: comparing single utilities is not new, since DKB and BDO already do it. I judged both only by their web pages and did not use the tools. Banks and auditors also analyse single utilities, just not in public.

What the tool offers: a city can see approximately which year its Stadtwerk reaches the limit, how it compares with similar utilities, and how much profit would have to stay in the company. Every input number leads back to a page in the annual report

**Table 1. Existing work compared with this tool**

| Source | Unit | Public | Looks ahead | City's profit decision |
|---|---|---|---|---|
| PwC for KfW (2025b) | 5 typical groups | Yes | Yes | Not modelled (p. 18) |
| DKB (2026) | Client vs 400+ | No | Mentioned on older page | Not mentioned |
| BDO (2026) | Client vs 900+ | No | Not mentioned | Not mentioned |
| **This tool** | **13 named utilities** | **Yes** | **Yes, to 2035** | **Yes** |

---

## 3. How the tool works

The rule of execution of the tool is **AI reads and extracts information, deterministic code calculates, and humans decide**. 

Annual reports look different for every Stadtwerk even though they have all followed the standard HBG and Unternehmenregister guidance/requirements; so reading them with fixed code could easily break and introduce a handful of work on the data extraction step; therefore, introducing AI handles this well. The calculation has to give the same result every time and be checkable; therefore, it is a collection of Python code. The decision stays with the city. In the running tool, AI is used in step 4 only. (During the project, AI also helped to search for reports, to write the code and documenting various documents; see the report.)


```mermaid
flowchart TD
    A["1. Choose the Stadtwerke<br/>random draw with fixed rules"]:::code
    B["2. Get the annual reports<br/>search and manual download"]:::human
    C["3. Find the right pages<br/>keyword search in the PDF"]:::code
    D["4. Read the figures<br/>Claude Haiku 5.5: value, unit, page, label"]:::ai
    E["5. Convert and check<br/>units, balance sheet, equity roll-forward"]:::code
    F["6. Review flagged values<br/>open the PDF page, confirm or correct"]:::human
    G["7. Stress model to 2035<br/>investment x choice of the city"]:::code
    H["8. Dashboard<br/>year, missing equity, options, peers"]:::code
    I["9. The city decides<br/>profit transfer, new equity, investment"]:::human

    A --> B --> C --> D --> E
    E -- "passes" --> G
    E -- "flagged" --> F --> G
    G --> H --> I

    classDef human fill:#FDE7C8,stroke:#B26B00,color:#000;
    classDef ai fill:#DDE8FF,stroke:#2F5BB7,color:#000;
    classDef code fill:#DDF2E3,stroke:#2E7D4F,color:#000;
```
*Figure 1. Orange = human, blue = AI, green = code. Figure was created by Claude Opus 5.5.

**Choosing the utilities (steps 1-2).** The sample was drawn with rules fixed before the draw. Out of 1027 grid operators from the official Bundesnetzagentur (2026), they were put in random order with a fixed seed. The first 60 were screened with AI support and a manual check, sorted into Agora's types, and 14 were selected. Medium-sized Stadtwerke are over-represented, with two types being short - this information is documented in the `docs/decisiosns.md` and `docs/sampling_method.md`. The newest annual reports (2024 or 2025) were downloaded by hand, mostly from the Unternehmensregister.

**Reading and checking the figures (steps 3-6).** A keyword search keeps only the balance sheet, income statement, cash flow and forecast pages. This has been possible through a combination of a data dictionary (where all keywords of needed inputs were specified) and the finding_pages.py code. After that, routing through OpenRouter using Claude Haiku 5.5 to copy each figure as printed, with unit, page and label. Code then converts units and checks basic accounting rules, e.g. that both sides of the balance sheet match. I checked the flagged values in the PDF, and corrections are logged.

**The stress model (step 7).** Each year until 2035:
1. The Stadtwerk invests, e.g. twice as much as today. Grants pay part.
2. It earns money on its old and new assets and pays interest on its debt.
3. The city takes its share of the profit. The rest stays in the company.
4. Whatever is still missing for the investment becomes new debt.
5. The model notes the first year below 25% and below 20%.

In short, the logic is: while investment makes the assets grow fast, equity only grows with the profit that stays. If the city takes most of the profit, the ratio falls. Investment plans are rarely public, so I use scenarios: 1.5x, 2x or 3x today's investment (the KfW path rises about 3x to its peak in 2033-34; PwC, 2025b, p. 2, p. 15), combined with three choices of the city: act as today, keep all profit, or no new equity. For utilities that fall below the line, four actions are tested: keep all profit, add equity every year, invest less, get more grants.

**Main assumptions:** 3.95% interest on new debt using the average of interest rate for loans under 1 million euros published by Deutsche Bundesbank (2026); 35 years useful life for new assets and the middle of the range for power grids (StromNEV, Anlage 1); new assets earn as much per euro as today's, which fits regulated grids (Bundesnetzagentur, 2024a) better than heat. If a report does not show the transfer share, or the year was a loss, 90% is assumed, slightly below the PwC median above. All sources and tested ranges: `docs/model_spec.md`, Table 3.


**Table 2. Steps and files**

| Step | Who | Files |
|---|---|---|
| 1. Choose | Code | `code/1_sampling/`, `docs/sampling_method.md` |
| 2. Get reports | Human | `data/sampling/checklist/` |
| 3. Find pages | Code | `find_pages.py` |
| 4. Read figures | AI | `extract_llm.py`, `prompts/extract_v2.txt` |
| 5. Check | Code | `derive_fields.py`, `check_inputs.py` |
| 6. Review | Human | `data/extracted/corrections.csv` |
| 7. Stress model | Code | `stress_model.py`, `run_model.py`, `docs/model_spec.md` |
| 8. Dashboard | Code | `dashboard_v3.html`, `downloads/` |
| 9. Decide | City | - |

---

## 4. Business model

The comparison stays public and free, because being public is the gap. Money would come from either or combination of these two groups:

- **A. Deep dive for single cities:** their own business plan in the model, what-if on the profit transfer, and a memo for the council. The problem is that cities have little money, and DKB and BDO already offer a first comparison for free. So A can only sell what those do not seem to offer: the effect of the city's own profit decision.
- **B. Yearly licence for owners of funding programmes** (state development banks, KfW, ministries, municipal associations): a screening list of who needs equity, when and how much. One buyer covers many utilities, but there are few buyers, sales take long, and they could build something similar themselves.

**Costs (based on assumptions).** AI reading costs about USD 0.01 per report (USD 0.14 for the full run of 14). The real cost is the human check, about 15 minutes per report (assumption). For all 872 utilities this is about USD 9 for AI and 218 hours of checking a year, so about EUR 11,000 at an assumed EUR 50 per hour. Finding the reports, sales and hosting come on top. So a few B licences could carry the free view. 

---

## 5. Can the results be trusted?

Throughout the project, not only the final result was tested and compare but as well as input data, the code and the model.

**1. Input data.** A first check on 5 utilities found the core figures in 4 of 5 reports. The AI matched 84.4% at first, and after adjusting certain fields in data_dictionary and verifying my own hand labels, it was 98.4%. This is probably a bit optimistic, since the prompt was improved on the same 3 reports. On 2 more reports, 16 of 17 fields were correct. The accounting checks passed 8 of 14 utilities in the first run and 13 of 14 after fixes.

**2. Code.** The code was verified against a simplified 3-year-model built on Excel (`results/handcheck_r05.xlsx`) for the utility Neubrandenburg, which resulted in a 100% match and 17 automatic tests passing. It noted to mention that AI made these test possible in instance by offer to write the code based on my check idea. 

**3. Model.** I ran the model with the inputs of the KfW study and fixed the pass rule beforehand so that 10% equity is needed for PwC's middle group. The test did fail since my model gives 4.8% and a total of EUR 28bn equity needed instead of 40bn based on PwC’s model. Two likely causes were found afterwards (my estimate of PwC's starting balance sheet was too high, and only fixed assets grow in my model). So my model is less strict than PwC's. For the 13 utilities, letting current assets grow brings a breach forward by at most one year, and no utility switches between "breach" and "no breach". This supports the asset calculation for one year, but cannot confirm a breach year.

**Dashboard.** A second AI reviewed it as a city treasurer: 16 points, 11 accepted, 4 in part, 1 left open. No real treasurer has tested it.

**What this means:** "falls below 25%" is a reason to look closer. "Stays above" is weaker evidence, because the model is less strict than PwC's. The breach year is "around" a year, not exact. Details: `docs/ai_log.md`, `docs/kfw_benchmark.md`, `docs/backtest.md`, `docs/dashboard_review.md`.

**Table 3. Tests**

| Test | Result | What it does not show |
|---|---|---|
| AI reading, 3 hand-labelled reports | 84.4% to 98.4% | Optimistic: same reports as prompt tuning |
| AI reading, 2 more reports | 16 of 17 | Labels partly made with Claude |
| Accounting checks | 8 of 14, then 13 of 14 | Errors that fit all rules |
| Excel recalculation + 17 tests | 54 of 54; all pass | That the specification is right |
| KfW/PwC benchmark | **Failed:** 4.8% vs 10% | Causes found afterwards |
| One-year backtest | -0.5 / -2.2 / -5.7 pp; 1.9 on 11 | A breach year |
| Second AI review | 11 / 4 / 1 of 16 points | A real treasurer's view |

---

## 6. Results

The final sample for the demonstration of model run is 13 Stadtwerke that has been randomly selected. Taking the case that investment will double as of status quo and the city do not acting differently: 9 of 13 Stadtwerke fall below 25% by 2030, and 8 of them also below 20% by 2034 (except Eutin). With 1.5x investment mulitplier it is the same nine, just moving the breach year to 2033. On another side, if city decide to retain all profits at its Stadtwerk, 5 of the 9 would stay above 25%.

A high ratio today is not a guarantee for example, the case of Speyer starts at 47.6% and falls below the line, while Neubrandenburg starts at 30.4% and does not. Kleve and Ettlingen look almost the same today (39.0% and 37.6%) but require different answers: they fall below the threshold for different reasons:

- **High payout:** Lehrte, Halberstadt, Kleve and Eichsfeld transfer all their profit. To stay above 25%, they would have to keep about 25%, 22%, 15% and 87% of it. Eutin already keeps half and would need about 98%. Here the city's own decision is the lever. For Kleve, keeping 15% means the city gets about EUR 9.8m less until 2035, which is less than the EUR 11.8m it would have to pay in as new equity, because lower debt also saves interest.
- **Weak earnings:** Ettlingen and Gunzenhausen made a loss, and Speyer earned EUR 1.4m while investing 21.7m. Keeping profit does not help when there is hardly any. What is left is new equity, less investment or better earnings.
- **Thin capital:** ZVO starts below the line. None of the four tested actions brings it back to 25%.

As a warning, the shares above assume that profit grows with the assets. If profit stays flat, Kleve must keep about 24% instead of 15% and for Eutin, the most optimistic option is that retaining all profits would save the situation. Second, the four utilities that pay out everything report a profit transfer contract. Such a contract normally requires the full transfer, with reserves only if economically justified (KStG, section 14), so keeping profit may require a change of the contract or paying the money back in as equity.

**Table 4. Results, central case.** "Missing equity" is the amount needed in 2035 to be back at 25%.

| Stadtwerk | Type | Latest ratio | Below 25% | Below 20% | Ratio 2035 | Missing equity 2035 | Above 25% if all profit stays? |
|---|---|---|---|---|---|---|---|
| ZVO (Ostholstein) | Regional operator | 21.2% | already | 2025 | 11.2% | EUR 184.8m | No |
| Eichsfeld | Small classic | 25.6% | 2025 | 2027 | 11.0% | EUR 7.8m | **Yes** |
| Eutin | Medium-sized | 26.0% | 2025 | - | 20.3% | EUR 8.1m | **Yes** |
| Lehrte | Medium-sized | 27.9% | 2027 | 2033 | 19.0% | EUR 9.1m | **Yes** |
| Halberstadt | Medium-sized | 29.9% | 2027 | 2029 | 13.7% | EUR 24.2m | **Yes** |
| Ettlingen | Medium-sized | 37.6% | 2028 | 2030 | 11.9% | EUR 46.8m | No |
| Kleve | Medium-sized | 39.0% | 2029 | 2034 | 18.9% | EUR 11.8m | **Yes** |
| Speyer * | Medium-sized | 47.6% | 2030 | 2032 | 16.0% | EUR 45.5m | No |
| Gunzenhausen * | Small classic | 54.5% | 2030 | 2032 | 3.1% | EUR 11.8m | No |
| Neubrandenburg * | Medium-sized | 30.4% | - | - | 32.8% | - | - |
| Wuelfrath | Small classic | 60.8% | - | - | 42.4% | - | - |
| Ribnitz-Damgarten | Small classic | 50.6% | - | - | 53.2% | - | - |
| Velten | Small wealthy | 80.7% | - | - | 88.0% | - | - |

\* The answer depends on one unusual year. With last year's profit, Speyer and Gunzenhausen stay above 25%, and Neubrandenburg falls below. The 14th sampled utility, EEV, is not in the stress test (one pipeline, almost no investment). For utilities with a 2024 report, the model starts in 2025.

The results describe these 13 utilities, not all of Germany. They are an early warning, not a forecast or a credit rating. All limitations are discussed in the 5-page report.

## References

Agora Energiewende, Stiftung Klimaneutralitaet, & Dezernat Zukunft. (2025). *Investitionen in eine zukunftsfaehige Daseinsvorsorge: Von kleinen Stadtwerken bis zum Konzern - wie gelingt die Finanzierung der Energienetze?* https://www.agora-energiewende.de/publikationen/investitionen-in-eine-zukunftsfaehige-daseinsvorsorge

BDEW Bundesverband der Energie- und Wasserwirtschaft, & EY. (2026). *Stadtwerkestudie 2026: Finanzierung der Energiewende-Infrastruktur - Herausforderungen und Loesungsansaetze*. https://www.ey.com/content/dam/ey-unified-site/ey-com/de-de/campaigns/stadtwerkestudie/documents/ey-bdew-stadtwerkestudie-2026.pdf

BDO. (2026). *Performance Benchmarking fuer Stadtwerke*. Retrieved December 8, 2026, from https://www.bdo.de/de-de/branchen/energiewirtschaft/performance-benchmarking-fuer-stadtwerke

Brilon, S., & Brueggemann, A. (2025, November 10). *Finanzierungsbedarf fuer die regionale Energie- und Waermewende aus Sicht der Energieversorgungsunternehmen* (KfW Research Fokus Volkswirtschaft Nr. 519). KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Fokus-Volkswirtschaft/Fokus-2025/Fokus-Nr.-519-November-2025-Finanzierungsbedarf-Energiewende.pdf

Bundesnetzagentur. (2024a). *Festlegung von Regelungen fuer die Bestimmung des kalkulatorischen Eigenkapitalzinssatzes fuer Neuanlagen im Kapitalkostenaufschlag* (BK4-23-002, decision of 17 January 2024). https://www.bundesnetzagentur.de/DE/Beschlusskammern/1_GZ/BK4-GZ/2023/BK4-23-0002/BK4-23-0002_Festlegung_DL_BF.pdf

Bundesnetzagentur. (2026). *Marktstammdatenregister: Oeffentliche Daten, Marktakteure (Marktfunktion Stromnetzbetreiber, Gasnetzbetreiber)* [Data set; licence dl-de/by-2-0]. Retrieved December 2, 2026, from https://www.marktstammdatenregister.de

Deutsche Bundesbank. (2026). *Effective interest rates of German banks / New business / Loans to non-financial corporations over EUR 1 million with an initial rate fixation of over 10 years* (Series BBIM1.M.DE.B.A2A.P.R.1.2240.EUR.N, SUD154) [Data set]. Retrieved December 4, 2026, from https://statistiken.bundesbank.de/statistiken-en/timeseries/BBIM1/M.DE.B.A2A.P.R.1.2240.EUR.N

Deutsche Kreditbank [DKB]. (2026). *Der Stadtwerkevergleich* [Brochure, June 2026]. Retrieved December 8, 2026, from https://broschuere.dkb-bank.de/stadtwerkevergleich/62851481/2

Deutsche Kreditbank [DKB]. (n.d.). *Stadtwerke im Branchenvergleich* [Older version of the web page]. Retrieved December 8, 2026, from https://www.beta.dkb.de/geschaeftskunden/services/stadtwerkevergleich

Koerperschaftsteuergesetz [KStG], section 14 (as amended). https://www.gesetze-im-internet.de/kstg_1977/__14.html

PwC. (2025a). *Kommunale Versorger und Konzerne - finanzielle Verfassung am Scheideweg: Aktualisiertes, kennzahlenbasiertes Benchmarking 2009-2021 fuer Energieversorger und ihre kommunalen Konzerne*. PricewaterhouseCoopers GmbH WPG. https://pwc.de/de/offentliche-unternehmen/pwc-studie-finanzielle-verfassung-kommunaler-versorger-und-konzerne.pdf

PwC. (2025b). *Wie laesst sich die Energie- und Waermewende finanzieren? Finanzierungsbedarf aus Sicht der Energieversorgungsunternehmen* [Study commissioned by KfW Bankengruppe]. KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Studien-und-Materialien/Finanzierungsbedarf-Energiewende.pdf

Statistisches Bundesamt (Destatis). (2026, April 1). *Kommunen verzeichnen im Jahr 2025 neues Rekorddefizit von 31,9 Milliarden Euro* (Pressemitteilung Nr. 114). https://www.destatis.de/DE/Presse/Pressemitteilungen/2026/04/PD26_114_71137.html

Stromnetzentgeltverordnung [StromNEV], Anlage 1: Betriebsgewoehnliche Nutzungsdauern (2005, BGBl. I S. 2236-2237, as amended). Retrieved December 4, 2026, from https://www.gesetze-im-internet.de/stromnev/anlage_1.html

Zeitung fuer kommunale Wirtschaft [ZfK]. (n.d.). *Studie: Profitabilitaet und Bonitaetskennziffern von Stadtwerken haben sich verschlechtert* [Article on the Scope Hamburg study]. Retrieved December 8, 2026, from https://www.zfk.de/unternehmen/nachrichten/studie-profitabilitaet-und-bonitaetskennziffern-von-stadtwerken-haben-sich-verschlechtert
