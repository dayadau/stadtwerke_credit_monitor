# One-year backtest of the stress model
*This has been created by AI and reviewed by Daya following the prompt, specifying the purpose and outlining the content of this document.*

## Summary (for the report)

I tested the stress model with a one-year backtest, the function `backtest()` in `code/3_model/run_model.py`. The model starts from the previous year's balance sheet, receives the actual investment of the report year, and predicts the equity ratio of the report year. The prediction is then compared with the published ratio. Three of 13 utilities have all the required figures. The predicted ratio is too low in all three: by 0.5 percentage points (pp) for Ettlingen, 2.2 pp for Neubrandenburg and 5.7 pp for Gunzenhausen. Since the ratio is equity divided by total assets, I compared both parts separately. Total assets are overestimated in all three cases (by EUR 3.5m, 10.0m and 4.9m). Fixed assets are predicted to within EUR 1.1m; almost all of the error comes from current assets, which the model holds constant but which fell in all three companies. Equity is wrong because the model repeats last year's profit. For Neubrandenburg this is the main cause: profit rose from EUR 0.2m to 7.3m. Ettlingen's small error is partly luck, because its profit error and its asset error offset each other. In a wider test with 11 utilities, the average absolute error is 1.0 pp for medium-sized utilities and 3.0 pp for small ones. The backtest supports the fixed-asset calculation. It does not show that the model can predict the year of a breach.

More details in docs/backtest.md

## 1. Where the backtest is

The backtest is part of the model run: function `backtest()` in `code/3_model/run_model.py`. It uses the same yearly calculation as the scenarios (`project()` in `code/3_model/stress_model.py`). `code/4_tests/backtest_summary.py` collects the results and splits the errors; it does not change the model.

## 2. What it does

The backtest calculates forward, not backward. It starts one year earlier and predicts a year for which the true result is already published. For a 2025 report:

1. Start: balance sheet of 31 December 2024 (the prior-year column of the 2025 report).
2. Predicted equity 2025 = equity 2024 + profit 2024 - transfer to the owner + capital paid in by the owner in 2025
3. Predicted total assets 2025 = total assets 2024 + actual investment 2025 - depreciation 2024
4. Predicted equity ratio = predicted equity / predicted total assets
5. Error = predicted ratio - published ratio, in percentage points (pp)

Investment, owner capital and the transfer share are taken from the report year, so they are not tested. Profit and depreciation are last year's values. Current assets (stocks, receivables, cash) stay at last year's level. Only for Velten, which has no bank debt, does the model add unused money as cash.

**Official and extended set.** The official backtest covers 3 of 13 utilities, because it also asks for last year's investment, which most reports do not show (decision D8). In a one-year forecast this figure has no effect on the result; the script checks this for every utility. The extended set therefore leaves the requirement out and covers 11 utilities. Eutin and ZVO are missing in both sets because last year's profit was not extracted.

## 3. Results

**Table 1. Predicted and published equity ratio**

| Utility | Classification | Set | Predicted,% | Published,% | Error, pp |
|---|---|---|---|---|---|
| Ettlingen | Medium-sized | Official | 37.1 | 37.6 | -0.5 |
| Neubrandenburg | Medium-sized | Official | 28.2 | 30.4 | -2.2 |
| Gunzenhausen | Small classic | Official | 48.8 | 54.5 | -5.7 |
| Lehrte | Medium-sized | Extended | 27.8 | 27.9 | -0.1 |
| Kleve | Medium-sized | Extended | 38.7 | 39.0 | -0.3 |
| Halberstadt | Medium-sized | Extended | 31.0 | 29.9 | +1.0 |
| Speyer | Medium-sized | Extended | 49.7 | 47.6 | +2.1 |
| Eichsfeld (EEW) | Small classic | Extended | 25.0 | 25.6 | -0.6 |
| Wuelfrath | Small classic | Extended | 63.5 | 60.8 | +2.7 |
| Ribnitz-Damgarten | Small classic | Extended | 47.8 | 50.6 | -2.9 |
| Velten | Small wealthy | Extended | 78.3 | 80.7 | -2.4 |

## 4. Results by classification

**Table 2. Average absolute error (extended set, which includes the 3 official utilities)**

| Classification | Utilities | Equity ratio, pp | Equity,% | Total assets,% | Simple forecast, pp |
|---|---|---|---|---|---|
| Medium-sized | 6 | 1.0 | 1.9 | 1.6 | 2.2 |
| Small classic | 4 | 3.0 | 1.5 | 7.7 | 2.9 |
| Small wealthy | 1 | 2.4 | 8.7 | 12.1 | 4.9 |
| **All** | **11** | **1.9** | **2.4** | **4.8** | **2.7** |

Simple forecast: the equity ratio stays as it was last year.

- **The error is about three times as large for small classic utilities as for medium-sized ones** (3.0 vs 1.0 pp). Without Gunzenhausen, the largest error, it is still twice as large (2.0 pp).
- **The difference comes from total assets, not from equity.** The equity error is similar (1.5 vs 1.9%), but the asset error is larger (7.7 vs 1.6%). A likely reason is size: a single payment changes a small balance sheet more. Gunzenhausen's cash fell by EUR 3.9m, which is 12% of its total assets.
- **The model beats the simple forecast for medium-sized utilities, but not for small classic ones.** For the 3 official utilities alone, both have an average error of 2.8 pp.

Two limits apply. The groups are small. And four utilities (Lehrte, Halberstadt, Kleve, Eichsfeld) transfer their whole profit, so a wrong profit cannot change their equity; three of them are medium-sized.

## 5. Equity or total assets?

**Table 3. Error in equity and total assets, EUR m (official set)**

| | Ettlingen | Neubrandenburg | Gunzenhausen |
|---|---|---|---|
| Equity, predicted | 51.1 | 129.1 | 16.1 |
| Equity, published | 50.5 | 136.2 | 15.4 |
| **Error in equity** | **+0.6 (+1.1%)** | **-7.1 (-5.2%)** | **+0.8 (+4.9%)** |
| Total assets, predicted | 137.8 | 458.5 | 33.1 |
| Total assets, published | 134.3 | 448.5 | 28.2 |
| **Error in total assets** | **+3.5 (+2.6%)** | **+10.0 (+2.2%)** | **+4.9 (+17.2%)** |
| of which fixed assets | -0.2 | +1.1 | 0.0 |
| of which all other assets | +3.7 | +8.9 | +4.9 |

**Table 4. What each part does to the equity ratio, pp**

| | Ettlingen | Neubrandenburg | Gunzenhausen |
|---|---|---|---|
| Wrong profit | +0.4 | -1.6 | +2.3 |
| Wrong total assets | -1.0 | -0.7 | -8.0 |
| **Total error** | **-0.5** | **-2.2** | **-5.7** |

The profit is corrected first, then total assets; another order would shift the parts slightly. Differences are due to rounding and, for Ettlingen, to EUR 0.03m of minority interests.

- **Total assets are too high in all three cases.** Fixed assets are almost right, so the rule "plus investment, minus depreciation" works for one year. The error comes from current assets.
- **Ettlingen's small error is partly luck.** Too much profit raises the predicted ratio, too many assets lower it, and the two offset each other.
- **The main cause differs:** profit for Neubrandenburg, total assets for Gunzenhausen.

## 6. Reasons in the annual reports

**Table 5. What changed in 2025, EUR m**

| | Ettlingen | Neubrandenburg | Gunzenhausen |
|---|---|---|---|
| Profit 2024 (= the model's prediction) | 0.4 | 0.2 | 0.2 |
| Profit 2025, published | -0.5 | 7.3 | -0.7 |
| Change in stocks | -1.4 | +2.1 | 0.0 |
| Change in receivables and other current assets | -1.9 | -15.5 | -1.0 |
| Change in cash | -0.3 | +4.5 | -3.9 |
| **Change in current assets** | **-3.7** | **-8.9** | **-4.9** |

Sources: balance sheets and income statements, Ettlingen pp. 5, 8; Neubrandenburg pp. 2, 4; Gunzenhausen pp. 7, 11.

**Ettlingen.** Profit fell from EUR 0.4m to a loss of 0.5m. The report names special effects in both years, higher purchase costs in the electricity business and a larger loss of the grid company (EUR -2.4m after -1.9m), partly offset by a better gas margin (p. 27). Current assets fell mainly because of lower stocks (EUR -1.4m) and other current assets (EUR -2.2m). The report does not explain these two changes for the group.

**Neubrandenburg.** Two large housing companies and the city had agreed on a smoothed district heating price for 2024 and 2025. This moved about EUR 3.7m of pre-tax profit from 2024 to 2025 (p. 24). It made 2024 worse and 2025 better by the same amount, so it accounts for about EUR 7.4m of the EUR 9.0m rise in pre-tax profit (my calculation from p. 25). A model that repeats last year's profit cannot see such a shift. Other current assets fell from EUR 24.2m to 7.1m; the report explains only EUR 1.5m of this, through lower VAT claims (p. 8).

**Gunzenhausen.** The report itself attributes the smaller balance sheet to lower cash (p. 3). Cash fell by EUR 3.9m: operations used 1.6m, investment 2.1m and financing 0.2m. The largest single item was the repayment of EUR 2.2m of state energy aid (p. 3). When a company pays a liability with its own cash, both sides of the balance sheet shrink and the equity ratio rises. The model cannot show this: it holds cash and other liabilities constant and finances a shortfall with new loans. The loss of EUR 0.7m instead of a small profit works in the other direction.

## 7. What this means for the results

- **Supported:** the calculation of fixed assets over one year.
- **Not tested:** the path to 2035. Interest on new debt, extra depreciation and earnings on new assets only start in year 2.
- **Current assets:** swings like those in 2025 can go in either direction and may reverse. In the backtest they made the model too pessimistic. In the KfW benchmark, growing current assets made it too optimistic (`docs/kfw_benchmark.md`, section 5). Both come from the same simplification.
- **Profit matters more for 2035,** because the model repeats the base-year profit every year. Neubrandenburg's 2025 profit includes the shifted EUR 3.7m (before tax). With the company's own plan for 2026 (EUR 3.0m), it falls below 25% in 2030 instead of not at all (`docs/model_spec.md`, section 12).

## Reproduce

`python3 code/4_tests/backtest_summary.py` writes `results/backtest/by_utility.csv` and `results/backtest/by_group.csv`. Fixed assets with their PDF pages are in `data/clean/backtest_fixed_assets.csv`.

## References

Neubrandenburger Stadtwerke GmbH. (2025). *Konzernabschluss 2025*. Unternehmensregister. https://www.unternehmensregister.de (file r05)

Stadtwerke Ettlingen GmbH. (2025). *Jahres- und Konzernabschluss 2025*. Unternehmensregister. https://www.unternehmensregister.de (file r02)

Stadtwerke Gunzenhausen GmbH. (2025). *Jahres- und Taetigkeitsabschluss 2025*. Unternehmensregister. https://www.unternehmensregister.de (file r15)

Files in `data/sampling/checklist/`; page numbers as printed ("Seite n von m").
