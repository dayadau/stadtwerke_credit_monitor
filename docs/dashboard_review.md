# Dashboard review by a second AI: from v2 to v3 (8 December 2026)
*This has been created by AI and reviewed by Daya following the prompt, specifying the purpose and outlining the content of this document.*

**In short:** A second AI (Claude Sonnet 5.5, in a separate chat outside the project) reviewed screenshots of the dashboard without knowing how it was built. It listed 16 points. Each point was checked against the stress model, the annual reports or the law before anything changed. 11 were accepted, 4 were accepted in part, and 1 (Kleve grants) is left as a known data gap (Daya, 9 Dec).

## 1. How it worked

| Step | Who | What |
|---|---|---|
| 1 | Claude (Opus 5.5) | Built dashboard v2 and wrote a neutral review prompt (section 5) |
| 2 | Daya | Gave the prompt and `dashboard_screens.pdf` (7 pages) to a second AI: Claude Sonnet 5.5, in a new chat outside the project, so it had no project history |
| 3 | Second AI | Answered as a city treasurer with 3 minutes, then listed 16 problems: `Dashboard_review_fix_list.pdf` |
| 4 | Claude (Opus 5.5) | Recalculated every estimate with the stress model, checked one balance sheet line in the PDF and one legal point |
| 5 | Claude (Opus 5.5) | Built v3 (`dashboard_v3.html`). Version 2 is kept for comparison |
| 6 | Daya | Decided on the open points (section 4) on 9 Dec |

## 2. The three most important findings

**The headline recommended far too much.** For Kleve, v2 said "One action is enough: keep all profit", which costs the city EUR 78.4m until 2035. The model already knew that keeping about 15% is enough, but this stood at the bottom of the page. In v3 the small solution comes first, with its cost: the city receives EUR 9.8m less until 2035.

**A correct calculation with a wrong meaning.** For ZVO, v2 said EUR 35.8m of new equity is needed every year. The search only allowed the same amount in every year, and the first year needs EUR 35.8m. Over 11 years this adds up to EUR 393m, about twice the real need. Version 3 shows EUR 35.8m once, then EUR 16.0m per year (EUR 196m in total).

**A hidden assumption.** In the model, profit grows with the assets. Kleve's profit doubles from EUR 4.5m to 9.5m. If profit stays flat, Kleve must keep about 24% instead of 15%, and for Eutin even keeping all profit is not enough. Version 3 says so next to the result.

## 3. All 16 points

| # | Point of the second AI | Check | Decision | Change in v3 |
|---|---|---|---|---|
| 1 | Headline recommends keeping all profit, although 15% is enough | Right. Its cost estimate of EUR 12m fits paying in (11.8m), but keeping profit costs the city 9.8m, because lower debt saves interest | Accepted | Small solution first, with total cost |
| 2 | ZVO: EUR 35.8m every year is not "just enough" | Right. Model: 35.8m once, then 16.0m per year. Eutin and Eichsfeld are not affected | Accepted | Two-step amount |
| 3 | Profit doubles in the model | Right. Flat profit: Kleve 24%, as estimated | Accepted | Flat-profit figure for each Stadtwerk where it applies; "no effect" explained |
| 4 | 4 of the 9 start from an unusual year; add "?" to all four | Half right. With last year's profit, only Speyer and Gunzenhausen stay above 25%. Halberstadt and Ettlingen fall below either way | In part | Warning above the table; "?" only for Speyer and Gunzenhausen |
| 5 | With 2024 reports, the model doubles investment from 2025, a year already over | Right | In part | Explained, and reported cells have a frame. Start year not changed: this would change the model |
| 6 | A profit transfer contract normally requires the full transfer | Right: whole profit, and reserves only if economically justified (KStG, section 14). Lehrte, Halberstadt, Kleve and Eichsfeld report such a contract | Accepted | Note for these four |
| 7 | Kleve: grants balance is 0, but grants are released every year | Right. EUR 6.8m stands under "Rechnungsabgrenzungsposten" (report p. 11, explained on p. 16). The main ratio and the breach year do not change. The ratio incl. grants in 2035 would be 24.9% instead of 21.4% | Open | None yet, see section 4 |
| 8 | Backtest result and AI accuracy are missing | Right | Accepted | Both shown under "How sure is this?" |
| 9 | Debt is hardly visible | Right | Accepted | Bank debt on the first page, net debt / EBITDA in the comparison table |
| 10 | The exact year looks too certain | Right. Kleve misses the line in 2029 by only EUR 0.09m | Accepted | "around 2029" |
| 11 | "Acts as today" means the same share, not the same euros; add "freeze the payment" as an action | The explanation is right. The action only works if profit grows, the weak point of #3. Rough test: it keeps Kleve above 25%, but not Lehrte, Halberstadt, Eichsfeld or Eutin | In part | Term explained, action not added |
| 12 | More grants seem to do nothing | Right, this follows from the equity definition | Accepted | Note in the table |
| 13 | Tornado chart: the 20% label looks like the label of the black line | Right | Accepted | Coloured marks at the real borders |
| 14 | Developer language | Right | Accepted | Reworded |
| 15 | "Equity ratio today" mixes 2024 and 2025 | Right | Accepted | "Latest reported equity ratio", with the year |
| 16 | Red box although the headline is about 25% | Matter of taste | In part | Rule explained under "Why 25% and 20%?", colour kept |

## 4. Open points (decided 9 Dec)

1. **#7, Kleve grants:** count the EUR 6.8m as grants, as for the other utilities? This needs a data correction and a new model run. **Decision (Daya, 9 Dec): left as it is, a known data gap.** Effect: only the ratio incl. grants (21.4% instead of 24.9% in 2035); the main ratio and the breach year do not change.
2. **#5, start year:** start the higher investment in 2027 for all utilities? Next step, not for this version.

**Limits of this review.** The second AI saw only 7 screenshots and no code. It is the same model family as the builder (Claude), only a different model and a chat without the project history, so it may share some blind spots. Claude built the dashboard and also checked the criticism, so the check is not fully independent. No real city treasurer has tested the dashboard.

## 5. The review prompt

```text
You are an independent reviewer. You did not build this dashboard. Be honest and specific, not polite.

CONTEXT
The "Stadtwerke Credit Monitor" is a solo master's project (course: AI in Finance). It is for German cities that own a municipal utility (Stadtwerk). It should answer: "Can our Stadtwerk pay for its energy transition investments without its equity ratio falling below 25%, and how much does the profit we take out change that?"
The data comes from the published annual reports of 13 utilities. A rule-based model projects each balance sheet to 2035. The result is an early warning, not a forecast or a credit rating.
The PDF shows screenshots: all 5 tabs for Kleve, then one tab each for Neubrandenburg and ZVO. In the real dashboard, every underlined number can be clicked to see its source. You cannot test this, so do not judge it.

STEP 1: FIRST IMPRESSION
Play a city treasurer with 3 minutes and no knowledge of the model. Use only the screenshots:
a) Is Kleve at risk, and when?
b) What can the city do, and what does it cost?
c) How far would you trust the result, and why?
Say where you found each answer, and where you got lost or had to guess.

STEP 2: REVIEW
1. Clarity: which words, numbers or charts are confusing?
2. Consistency: do any numbers or statements contradict each other within or between tabs? Quote both places.
3. Interpretation: does each bullet under "What the results mean" follow from the numbers shown? Is anything overstated, one-sided or missing?
4. Finance logic: which assumption or conclusion would a credit analyst attack first?
5. Design: does the layout lead the eye to what matters most?

RULES
- For every point, name the page and quote the exact text or number.
- Separate "error", "unclear" and "matter of taste".
- If you cannot verify something from the screenshots, write "cannot verify". Do not guess.
- Do not invent problems to fill the list. If a part works, say so in one line.

OUTPUT
1. Your answers to step 1
2. A table, most important first: Page | Quote | Problem | Type | Suggested fix | Effort (small / medium / large)
3. The 3 fixes to make if there is only 1 hour left
4. The strongest part of the dashboard, in one sentence

Use simple English.
```

## References

Koerperschaftsteuergesetz [KStG], section 14. https://www.gesetze-im-internet.de/kstg_1977/__14.html

Stadtwerke Kleve GmbH. (2026). *Jahresabschluss zum 31. Dezember 2024*. Unternehmensregister. https://www.unternehmensregister.de/ (local copy: `data/sampling/checklist/r16_JA_2024.pdf`)
