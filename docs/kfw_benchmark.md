# Benchmark of the stress model against KfW/PwC (2025)
*This has been created by AI and reviewed by Daya following the prompt, specifying the purpose and outlining the content of this document.*

## Summary

To test my stress model, I fed it the inputs of the KfW/PwC study (PwC, 2025) and compared the results. I had fixed the pass rule before the run: for PwC's middle group, the equity need should be 10% of investment by 2035. The test failed: my model gives 4.8%. For the whole market it gives an equity need of EUR 28 bn instead of 40 bn. Depreciation (+1%) and the net financing need (-8%) are close, and the groups come out in the right order. Two causes can explain the gap. First, PwC does not publish the size of its starting balance sheet, and the AI's estimate was probably too high. Second, my model lets only fixed assets grow, not receivables, stocks and cash. Adjusting for both gives EUR 42 bn. I found these causes after seeing the gap, so they are an explanation, not a proof. My model is therefore less strict than PwC's, and a result of "no breach" is weaker evidence than "breach".

More details in docs/kfw_benchmark.md

## 1. Inputs

All inputs come from the published study. Claude (AI) read them from the PDF and entered them in `code/4_tests/kfw_benchmark.py`. I compared the figures on pp. 3, 18, 22 and 24 with the PDF myself; all match.

**Table 1. Inputs printed in the study**

| Input | Value | PwC (2025) |
|---|---|---|
| Size of the five utility groups | 1/5 each of total assets | p. 16 |
| Starting equity ratio, groups 1 to 5 | 20 / 25 / 32 / 39 / 44% | pp. 16-17 |
| Share of total investment, groups 1 to 5 | 30 / 20 / 20 / 20 / 10% | pp. 16-17 |
| Fixed assets | 80% of total assets | p. 18 |
| Financial debt | 45% of total capital | p. 18 |
| Grants on the balance sheet | 10% of fixed assets | p. 18 |
| Depreciation and release of grants | Straight line, 20 years | p. 18 |
| New grants | 20% of heat, 5% of power grid investment | p. 18 |
| Minimum equity ratio | 25% | p. 22 |

Three inputs are not printed and had to be derived:

- **Investment per year.** PwC prints only multi-year sums. The yearly values were measured from the bars in Abb. 1 (p. 15). Their sums match the printed table: 137.9 vs 138 (2025-2030) and 204.6 vs 205 (2031-2035), in EUR bn.
- **Total assets at the start.** Estimated at EUR 289 bn: bank loans of about EUR 130 bn (p. 5) divided by the 45% debt share (p. 18). This is the weakest input.
- **Grants for gas grids.** Set to 5%, as for power grids. Gas grids are only EUR 5 bn of 343 bn.

PwC's equity need per group was read from the bars in Abb. 4 (p. 22). The values add up to the printed totals of EUR 12 bn and 40 bn (Tab. 6, p. 23).

## 2. Assumptions

For this test, the investment path, asset life (20 instead of 35 years), grants and the treatment of profit were set to PwC's assumptions. PwC names no retained profit as a source of funds (pp. 18, 20), so equity does not grow here. Interest was set to zero, which has no effect when no profit is kept. These points cannot explain a gap. The differences in Table 2 remain.

**Table 2. Remaining differences between the two models**

| Difference | Expected effect on my equity need |
|---|---|
| The starting total assets are an estimate | Too low, if the estimate is too high |
| Current assets (receivables, stocks, cash) stay constant in my model; PwC does not say | Too low, if they grow in PwC's model |
| All old assets have 20 years left in my model; PwC does not say | Too high, if PwC uses mixed ages |
| Depreciation starts one year after the investment in my model; PwC does not say | Slightly too high, if PwC starts in the same year |
| PwC's stated grant rates give EUR 39.5 bn until 2035, but PwC reports 32 bn (p. 3) | None, this changes only debt |

The expected effects follow from the model's logic. They were written down after the test (8 December), so they are not a forecast.

## 3. Method

Each PwC group runs through the same yearly calculation as a Stadtwerk in the tool:

1. Total assets = total assets of last year + investment - depreciation
2. Required equity = 25% of total assets
3. Equity need = required equity - equity at the start (highest value up to 2035)

**Table 3. Example: group 3 until 2035**

| | EUR bn |
|---|---|
| Total assets at the start (289 / 5) | 57.8 |
| + Investment (20% of 342.5) | 68.5 |
| - Depreciation | 39.1 |
| = Total assets in 2035 | 87.2 |
| Required equity (25%) | 21.8 |
| - Equity at the start (32% of 57.8) | 18.5 |
| **= Equity need** | **3.3** |

This is 4.8% of the group's investment (3.3 / 68.5).

## 4. Results

**Table 4. Whole market until 2035, EUR bn**

| | PwC | My model | Difference |
|---|---|---|---|
| Depreciation | 193 | 195.5 | +1% |
| Net financing need | 138 | 127.5 | -8% |
| **Equity need** | **40** | **27.8** | **-31%** |

**Table 5. Equity need by group until 2035**

| Group (starting equity ratio) | PwC, EUR bn | My model, EUR bn | PwC,% of investment | My model,% of investment |
|---|---|---|---|---|
| 1 (20%) | 19 | 17.1 | 19 | 16.6 |
| 2 (25%) | 9 | 7.4 | 14 | 10.7 |
| 3 (32%) | 7 | 3.3 | 10 | 4.8 |
| 4 (39%) | 5 | 0.0 | 7 | 0 |
| 5 (44%) | 0 | 0.0 | 0 | 0 |

PwC figures: Tab. 1 (p. 3), Abb. 4 (p. 22), Tab. 6 (p. 23), Tab. 7 (p. 24).

Until 2030 the totals are close (PwC 12, my model 11.5). Until 2035 the model gives too low an equity need. In percent, the gap is largest for groups 3 and 4, which start with a solid equity ratio.

## 5. Explaining the gap

The first run also changed one input at a time. A smaller starting balance sheet (EUR 200 bn) raised the equity need to EUR 37.7 bn, and growing current assets raised it to 36.1 bn. A second test therefore combined these two changes.

**Table 6. Equity need until 2035 after each change, EUR bn**

| | Group 1 | Group 2 | Group 3 | Group 4 | Group 5 | Total | Group 3,% of investment |
|---|---|---|---|---|---|---|---|
| First benchmark | 17.1 | 7.4 | 3.3 | 0.0 | 0.0 | 27.8 | 4.8 |
| + Starting total assets of EUR 184 bn, old assets of mixed age | 16.5 | 7.8 | 5.3 | 2.7 | 0.0 | 32.3 | 7.7 |
| + Current assets grow too | 20.2 | 9.8 | 7.2 | 4.6 | 0.0 | 41.8 | 10.5 |
| PwC | 19 | 9 | 7 | 5 | 0 | 40 | 10 |

- **Cause 1: an input of the benchmark.** If old assets have mixed ages, PwC's depreciation until 2030 (EUR 89 bn, p. 3) fits starting total assets of EUR 184 bn, not 289 bn. This does not affect the tool, which uses each utility's real balance sheet.
- **Cause 2: a limit of the model.** Only fixed assets grow. If fixed assets stay at 80% of total assets, every new euro of fixed assets brings 25 cents of current assets, which also need equity.

The EUR 184 bn was set using depreciation only, not the equity figures. Still, both causes were found after seeing the gap, and PwC does not publish its formulas. They reproduce PwC's numbers but do not prove how PwC calculated.

## 6. What this means for the 13 utilities

Cause 2 also applies to the utilities in the tool. With growing current assets (no extra interest or earnings included), their equity ratio in 2035 is 0.3 to 7.6 percentage points lower. A breach of the 25% line comes at most one year earlier (Speyer 2029 instead of 2030, Kleve 2028 instead of 2029). No utility changes between "breach" and "no breach". The model was therefore kept, and the point is reported as a limitation.

The benchmark tests the formula, not the results of single utilities. Those also depend on the extracted data and on the base year.

## Reproduce

`python3 code/4_tests/kfw_benchmark.py` writes `results/kfw_benchmark/` (Tables 4 and 5). `python3 code/4_tests/limitation_tests.py` writes `results/limitation_tests/` (Table 6 and section 6).

## References

PwC. (2025). *Wie laesst sich die Energie- und Waermewende finanzieren? Finanzierungsbedarf aus Sicht der Energieversorgungsunternehmen* [Study commissioned by KfW Bankengruppe]. KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Studien-und-Materialien/Finanzierungsbedarf-Energiewende.pdf
