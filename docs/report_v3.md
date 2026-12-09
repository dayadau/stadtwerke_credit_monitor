
# Stadtwerke Credit Monitor – 5 Pages Report

### 0. Summary
The Stadtwerke Credit Monitor is a public dashboard for the analyst on the city's side who manages its Stadtwerk. It shows when a named Stadtwerk's equity ratio could fall below 25% until 2035 as energy transition investment rises, and how much the city's profit transfer changes that. AI (Claude Haiku 5.5) reads the figures from published annual reports; code checks them and runs the stress test. For 13 utilities, doubled investment with the city acting as today pushes 9 below 25% by 2030, and for 5 of them keeping the profit in the company would be enough. The main limitation is that one reported year is frozen and investment comes from scenarios, so the result is an early warning, not a forecast, and it has not been tested with real cities.

### 1. AI workflow

The AI model that has been supported the ideation, execution and evaluation for the project is mainly Claude Opus 5.5, which exception of the AI involvement in extracting the financial information from PDF is Claude Haiku 5.5. The reason for only using Haiku 5.5 model for the data extraction come down to the ratio between cost and quality. I tested using OpenRouter API between three models (Haiku 5.5 (USD 0.03 for 3 reports, about 1 cent each) vs Sonnet 5.5 (USD 0.46) vs Nemotron 3 Ultra (free which could not processed) - details about the testing can be found in docs/ai_log.md (2026-12-06, model comparison on the gold set).

AI was involved in all part of the project. Starting off with the ideation phase. The initial idea is the trading risk monitor for energy trading business, which is the gap I first realised during the professional experience. However, while doing market research and with the dig deep support from Claude; it turns out that there is already provider such as Openlink Endur providing the service. Due to pivot less than a month before the deadline, Claude Opus 5.5 help me organise the idea dumping and searching for the appropriate paper that related to initial idea. While reading the paper for understanding the approach that PwC and KfW took for the study, AI help in spotting the gap which is the base of the product. 

Moreover, with the time shortage due to pivoting, Claude help with coding majority of the model as well as supporting in documenting decisions has been made through out the project which support for reflecting when writing the report. AI was not being used for coming up with the model assumptions and financial instruments needed; these decisions were mine (docs/decisions.md). Claude wrote them down as the model specification (docs/model_spec.md), which I then reviewed and changed. The calculation of the stress model itself has no AI in it. The process tree which has been included in the README file show that for the product, only the extraction of data from PDF involved AI. AI is more of the assistant when building and testing the product. 

### 2. Iteration and AI work verification
Since there many different iteration and verification happen during the project, I selected those that has major impact on the model specification and the result of the model.

First, AI first suggesting the prompt_v2 (prompts/extract_v2_0.txt). While hand-labelling the gold set, I have a look through where the mistakes typically land. It was mainly due to the wording and the differences in each report reporting style. For example, emission-allowance Sonderposten, cash pooling is not equity, prior year in another unit. After deciding new rules, AI updating the prompt to v2.1 (prompts/extract_v2.txt) and the "data_dictionary" which including the second unit for a new field. To see whether the new rules helped, I ran the old prompt_v2 on the gold set afterwards. The main score was the same (98.4%), but the previous year figures were not picked up correctly with v2 (72.7%, below 80%) and improved to 97.0% with v2.1. All of this came from the second unit in one report (EEV); the other rules did not change any scored value. It has also been documented in docs/ai_log.md with the subheading "2026-12-07 – Old prompt v2 vs v2.1 (D6)".

Second, I then run the stress model and asked Claude to check the whole project for consistency and to list every issue that needed my decision. For this, based on the stress model results I run, Claude looked for implausible results and collected the open issues in archive/open_decisions_2026-12-06.md.
Notably is for Velten which its equity ratio reached 127.6%. When have a deeper look, I noticed that unlike other utilities in the stress test, Velten has no bank debt. While the model used the outstanding cash from investment to repay debt, it kept deducting when debt was at zero. This created an artificial negative debt instead of cash, and since total assets was small, the equity ratio is undoubtedly too high. On the other hand, while the equity ratio exceed normal convention, all automatic tests had passed because the balance sheet still added up. This was an error in the code written by Claude, and the tests written together with that code could not catch it. I decided that bank debt cannot fall below zero and that the rest is counted as cash. After this change in the stress model, Velten's equity ratio in 2035 is 88.0%.

Third, To test my stress model, Claude extracting the input information that can be found in the KfW/PwC study (PwC, 2025) and compared the results. I checked these inputs against the PDF myself (pp. 3, 18, 22, 24). I had fixed the pass rule before the run: for PwC's middle group, the equity need should be 10% of investment by 2035. The test failed: my model gives 4.8%. For the whole market it gives an equity need of EUR 28 bn instead of 40 bn. Two of the causes could be the reason for the differences. First, the report by PwC and KfW even though indepth discussion about the topic and interpreting the result, it however do not publish the size of the starting balance sheet which it is estimated by taking the assumption that total asset is the total amount that include both bank loan and equity. Which bank loan is EUR 130 bn (p. 5) divided by the 45% debt share (p. 18). 
Second, my model lets only fixed assets grow, not any financial assets such as receivables, stocks and cash. Since I leave it out from the model (the fact that it is not growing), it reduces the equity financed burden. Both causes above were found after I saw the gap, so they explain it rather than prove it. More details please refer to docs/kfw_benchmark.md

Fourth, after running the final stress test code version, Claude built a quick Excel sheet where I can hand calculated the stress test model for 3 years for the utilities r05 - Neubrandenburg (results/handcheck_r05.xlsx). A Python script by Claude compared them: the values are 54/54 equal. Since Claude wrote the formulas from the model specification, this shows that the code follows the specification, not that the specification is right.

Fifth, the gold set that I labelled by hand to check the AI extraction. Haiku and Sonnet both matched 84.4% of the fields at first. When I looked up the ten disagreements in the PDFs, seven were my own labelling mistakes (e.g. two capex lines swapped) and none was a clear AI reading error. After correcting them, the score is 98.4%. Some labels were edited after my last commit, but before I opened the AI answers; with the committed labels the first score is 81.5% (docs/decisions.md, 6 and 9 Dec).

Lastly, since the introduction of the new asset lifetime from the guidance of StromNEV Anlage 1 (which is different from the assumption from the base study). I did give Claude a file and asking to change the model_spec, code for stress_model and running the test for what has been changed. It spotted its own error of implementing through the sensitivity check, here is for the calculation of cash flow: profit was calculated as a return on assets after depreciation, and depreciation was then added back to get the cash (depreciation only decreases asset value but not cash). This logic lead to the dilemma that a longer asset life time still decreased the equity ratio. Therefore, profit is now calculated from EBITDA and the depreciation now cancels out of cash.

### 3. Documentation

The progress can be followed in the GitHub commits and in three documents:

- **`ai_log.md`** records how AI was used: the tool, the prompt, the output, how it was checked, what went wrong and how it was fixed. It has 31 entries, and the failed attempts are kept in there as well.
- **`decisions.md`** records what was decided, when and why. ~~`
- **The vibe coding project plan** is a Claude artifact (copy in `project_plan.md`) with the tasks for each day. Each task was tagged as [BRAIN] for me, [AI] for Claude or [AGENT] for batch jobs.
- **`AI_documents-change.md`** lists every file Claude created or changed, with my prompt. The exact extraction prompts are versioned in `prompts/`, and the prompt for the dashboard review is in `dashboard_review.md`, section 5.

The work was split as follows:

| AI outputs | External inputs | My own work |
|---|---|---|
| Code, data extraction, written model spec (from my decisions), Excel formulas for the hand check, drafts of the documentation. | Annual reports, KfW/PwC, Agora, Destatis, Bundesbank | Choice of customer, decisions behind the model and its assumptions, hand-labelled gold set, checks against the PDFs, running the Excel recalculation, dashboard visualisation direction, final interpretation |

### 4. Interpretation
If investment doubles and the cities act as today, 9 of the 13 Stadtwerke are below an equity ratio of 25% by 2030. This does not depend on the exact doubling: with only 1.5 times the investment, the same nine still end up below the line, just later (by 2033).

More interesting is the split behind the nine. For five of them (Lehrte, Halberstadt, Kleve, Eichsfeld and Eutin), the city's profit decision makes the difference: if all profit stayed in the company, they would stay above 25%. Eichsfeld and Eutin are close calls, since their accounts are from 2024, so the deciding year 2025 has already passed. For the other four, keeping the profit is not enough. Ettlingen, Speyer and Gunzenhausen earn too little, and ZVO already starts below the line. For Speyer and Gunzenhausen, however, this rests on one weak year.

For the analyst on the city's side, this is the value of the tool: it shows early whether keeping profit is enough or whether new equity is needed. Kleve and Ettlingen look almost the same today (39.0% and 37.6%). But Kleve would only have to keep around 15 to 24% of its profit, while for Ettlingen even keeping everything does not help. A group average would hide this. Keeping the profit is also not that simple: the utilities that transfer all their profit have a profit transfer contract, which may have to be changed first (KStG, section 14).

The results should not be stretched further than that. They are neither a forecast nor a credit rating, and they only describe these 13 utilities. Also, "falls below" is stronger evidence than "stays above", because my model is less strict than the one by PwC. The full results are in docs/product_documentation.md, section 6.

### 5. Limitations
The first limitation circles back to the base study from KfW and PwC, which I used as the gap for the purpose of this product. The product kick-off is only based on this study, together with the analysis by Agora and my personal professional experience as a working student in the energy sector. No interviews or extensive market and customer research have been done. Banks and auditors also analyse single utilities: DKB and BDO already compare hundreds of them, but not in public (DKB, 2026; BDO, 2026), so what my product adds is mainly the public and comparable view. So the problem itself is documented, but whether a city would really use or pay for the tool is still open.

Second, the stress test model is not as extensive as the base study by PwC. One reason is that it assumes that only fixed assets grow, while current assets like cash and receivables stay the same. For my 13 utilities, letting them grow too would bring a breach forward by one year at most, and no utility changes between "breach" and "no breach".

Third, the model takes one single year and freezes it until 2035, so an unusually good or bad year drives the whole result. When I replaced the profit with the one from the year before, the answer "below 25% or not" flipped for 3 of 11 utilities. Investment plans are also rarely public, so I had to work with scenarios instead. That is why the tool should be read as an early warning and not as a forecast.

Fourth is the validation and the sample, which are both quite thin. In a one year horizon, only three of 13 utilities have all the required figures, and the predicted ratio is too low in all three (between 0.5 to 5.7pp). Fixed assets are predicted quite well (within EUR 1.1m). So the backtest supports the fixed-asset calculation, but it does not show that the model can predict the year of a breach (more details in docs/backtest.md). The AI extraction was also only scored on three reports, the same ones I tuned the prompt on, and by mistake not the first three under my own selection rule. On two other reports, 16 of 17 fields were correct. And since no small, highly indebted utility made it into the sample, my results say something about these 13 utilities, not about Germany as a whole.

Lastly, the equity ratio threshold might not always hold true. The 20% is a typical minimum in loan contracts, and PwC adds a 5-point buffer on top to get to 25% (PwC, 2025, p. 22). However, energy utilities are special since they have a city behind them. Therefore, despite a low equity ratio, they may still get their bank loans. What the tool shows is the pressure on the city as the owner, not the risk that the Stadtwerk goes bankrupt.

### 6. Future Extension
Besides tackling the limitations above, the tool has room to grow. The first step, is validating the problem statement back the tool by interview different city finance offices. Beside those, below are some recommendations of further improving/expanding the product capability:

1. **Document upload and AI chatbot**
The analyst on the owner's side could upload internal documents, such as the investment plan, as PDF or text. AI extracts the figures, and they replace my assumption of doubled investment. The analyst could then ask the chatbot questions like "What happens if the profit transfer is halved?" without knowing any code. The chatbot only changes the inputs and runs the existing model and trigger the deterministic stress model code.
3. **More utilities and a yearly update**
The sample would grow from 13 to all Stadtwerke that fit the Agora clusters, and new annual reports would be added automatically every year. The city gets a fairer comparison with similar utilities.
4. **Monte Carlo simulation**
The current product only show as if utility falls below 25% in different fixed multiplier scenarios. The simulation would show how likely this is. I got to see this method in practice from my work as business support for one trading desk on energy trading floor where it is used to monitor stress scenarios. However, Monte Carlo simulation add-in only truly add value if the expansion in number 3 being realisation, since 13 utilities sample size are too few for reliable ranges of simulation.

## References List

Agora Energiewende, Stiftung Klimaneutralitaet, & Dezernat Zukunft. (2025). *Investitionen in eine zukunftsfaehige Daseinsvorsorge: Von kleinen Stadtwerken bis zum Konzern - wie gelingt die Finanzierung der Energienetze?* https://www.agora-energiewende.de/publikationen/investitionen-in-eine-zukunftsfaehige-daseinsvorsorge

BDO. (2026). *Performance Benchmarking fuer Stadtwerke*. Retrieved December 8, 2026, from https://www.bdo.de/de-de/branchen/energiewirtschaft/performance-benchmarking-fuer-stadtwerke

Deutsche Kreditbank [DKB]. (2026). *Der Stadtwerkevergleich* [Brochure, June 2026]. Retrieved December 8, 2026, from https://broschuere.dkb-bank.de/stadtwerkevergleich/62851481/2

Koerperschaftsteuergesetz [KStG], section 14 (as amended). https://www.gesetze-im-internet.de/kstg_1977/__14.html

PwC. (2025). *Wie laesst sich die Energie- und Waermewende finanzieren? Finanzierungsbedarf aus Sicht der Energieversorgungsunternehmen* [Study commissioned by KfW Bankengruppe]. KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Studien-und-Materialien/Finanzierungsbedarf-Energiewende.pdf

Stromnetzentgeltverordnung [StromNEV], Anlage 1: Betriebsgewoehnliche Nutzungsdauern (2005, BGBl. I S. 2236-2237, as amended). Retrieved December 4, 2026, from https://www.gesetze-im-internet.de/stromnev/anlage_1.html
