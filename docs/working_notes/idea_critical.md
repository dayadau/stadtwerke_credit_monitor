# Critical Thinking for Model Spec
## WHAT "COMPANY SIMULATION" MEANS

PwC builds a simplified balance sheet and cash-flow model for each group and rolls it forward year by year to 2050. Each year:

• Investments follow the time path (EUR 14bn in 2025, peaking at ~43bn in 2033–34)
? Ask: Is this assumption based on what they predict and study or based on the company financial report
*Answer:* This is top-down approach where they takes from range of different studies.

• More assets mean more depreciation (straight-line over 20 years)
? Ask: Why straight-line, and why 20 years - if I am asking this questions, then is there any general knowledge I should get it straight?
*Answer:* Straightline because under HGB accounting, it is default and the most simple option of evaluating 

• Grants come in (20% of heat investment, 5% of grid investment) and are released over 20 years
? Ask: Is this asusumption or scenario generate by PwC?
*Answer:* Come from PwC assumtion, have a look at KfW footnote 8 for details

• Loans are repaid in equal parts over 20 years
? Ask: Why do we make this assumption? Normally, when making assumption like this, do we need to proof or explain anything that "make it make sense in scientific way"
*Answer:* Justifying the assumption in three ways
    1. Data: take from the company itself. What they assume for themselve
    2. Source: cite a study, regulation or market practice. For example, most of infrastructure loan runs for 20 years
    3. Sensitiviy: if method 1 and 2 is not possible, then how much the final results hange if we change the assumption (Ask: is it regression or partial regression). 

• Yearly gap = investment minus internal financing (depreciation minus repayments minus grant release)

• Then it asks how much equity must be added to keep the equity ratio at 25%. The rest is new debt.

25% = the ~20% minimum banks usually require in loan covenants (conditions written into the loan contract) + a 5% safety buffer.

### NOT modelled: interest rates, profits, payouts to the city, taxes, and whether banks actually lend that much.
? Ask: Within this list, what can potentiall change the result the most if modelled? Based on with paper or research and/or "side" calculation make you say so
*Answer:* Recommend to adding the assumption that the Stadtwerke get to keep 50% of their profits retain at the company

## HOW THE GROUPS ARE SPLIT

Two criteria: the starting equity ratio and the share of the total investment need. They are based on quartiles of PwC's database of municipal utilities' balance sheets.
? Ask: I dont understand these to be honest, why can you sy that 44% / 10% is pure gas suppliers and no grid-build out. Because the requirement to invest is low but grid investment normally take up large part or?

G1: 20% equity ratio, 30% of investment (big-city utilities with loss-making transport/pools and heavy district heating)

G2: 25% / 20%

G3: 32% / 20% (median)

G4: 39% / 20%

G5: 44% / 10% (e.g. pure gas suppliers, no grid build-out)

## OUTCOME
New equity needed by 2035, as% of the group's investment: G1 19%, G2 14%, G3 10%, G4 7%, G5 0%. G1 alone is ~40% of the sector's equity need, and 85% of the need comes by 2035.
? Ask: What is the meaning of this outcome, what is the "so what"? Does it mean that now the Stadtwerke must ask themselve how to secure those investment before 2035 to not run into not enough financing or? 


## STRENGTHS

• Shows weak utilities that a sector average would hide

• Simple, transparent, easy to explain

• Gives one market-wide number for policymakers

## WEAKNESSES

• Only 5 "typical" utilities, assumed equal in size

• No income statement, so no stress on interest rates or profits

• One fixed path (a middle scenario), no stress scenarios

• Fixed 25% target; ignores other covenants like debt/EBITDA (debt divided by operating earnings)

• Doesn't model how much banks can lend

## VS YOUR TOOL

Theirs is top-down: the whole market, asking how much money is needed. Yours is bottom-up: one Stadtwerk and its own plan, asking whether its equity holds up under stress. Your advantage: real company data plus stress scenarios.

### Ideas to borrow:
Use their mechanics as your base case (the depreciation/repayment/grant-release logic, plus an equity top-up to reach a threshold)
? Ask: might I ask why should I base my model on the base case then?

Benchmark against the groups ("you look like G2")
? Ask: Benchmarking to compare with your peers if you are doing good or bad or? So might benefit the internal view of each Stadtwerke right (bottom-up) then comparing help the Stadtwerke to do what or know what?

Show the equity injection needed to stay above the threshold, not just the ratio
? Ask: Be more explicit because I am not sure if I understand what ou said

Make the threshold adjustable (20% covenant vs 25% with buffer)
? Ask: Adjustable based on what characteristics, like based on Stadtwerke financial situation or let the user determine

Add what they leave out: interest rates, profit transfers to the city, debt/EBITDA (their starting value is 3.1x)
? Ask: Same questions as above, "Within this list, what can potentiall change the result the most if modelled? Based on with paper or research and/or "side" calculation make you say so"

## References

Added by Claude (4 Dec): page references for the points above - investment path p. 2 and p. 15; depreciation, grants, repayment and the 3.1x leverage p. 18; internal financing p. 20 (Tab. 5); 25% and footnote 8 p. 22; groups G1-G5 pp. 16-17; equity need by group p. 24 (Tab. 7). Printed page numbers of PwC (2025).

Brilon, S., & Brueggemann, A. (2025, November 10). *Finanzierungsbedarf fuer die regionale Energie- und Waermewende aus Sicht der Energieversorgungsunternehmen* (KfW Research Fokus Volkswirtschaft Nr. 519). KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Fokus-Volkswirtschaft/Fokus-2025/Fokus-Nr.-519-November-2025-Finanzierungsbedarf-Energiewende.pdf

PwC. (2025). *Wie laesst sich die Energie- und Waermewende finanzieren? Finanzierungsbedarf aus Sicht der Energieversorgungsunternehmen* [Study commissioned by KfW Bankengruppe]. KfW. https://www.kfw.de/PDF/Download-Center/Konzernthemen/Research/PDF-Dokumente-Studien-und-Materialien/Finanzierungsbedarf-Energiewende.pdf
