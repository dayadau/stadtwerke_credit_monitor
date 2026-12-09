# Stadtwerke Credit Monitor – product workflow (customer journey)
*This has been created by AI and reviewed by Daya following the prompt, specifying the purpose and outlining the content of this document.*

**User:** a city that owns a Stadtwerk – the *Beteiligungsmanagement* (office managing the city's company holdings) or the *Kaemmerei* (treasury).
**Job to be done:** "Before the budget is set or the council decides on our Stadtwerk's profit transfer or a capital request, I need to know how close our Stadtwerk is to its limit – and how it compares with its peers."

**Design principle:** AI reads and writes, code calculates, humans decide.
- AI only where it adds something code cannot do: finding and reading messy PDFs, and writing plain-language text.
- All numbers in the model come from deterministic code, so results are reproducible.
- A human confirms anything the automatic checks flag.

## Journey at a glance

```mermaid
flowchart TD
    T["0 · Trigger<br/>new annual report · budget planning · capital request"]:::human
    S["1 · Pick your Stadtwerk<br/>or upload its annual report"]:::human
    C["2 · Collect reports<br/>stadtwerke-report-check skill<br/>→ data/raw + sources.csv"]:::agent
    P["3a · Page finder<br/>keyword search in PDF text"]:::code
    X["3b · Extract figures<br/>LLM, prompt v2 → JSON<br/>value · unit · page · label"]:::ai
    K["4a · Automatic checks<br/>balance sheet adds up?<br/>ratio vs stated ratio"]:::code
    R["4b · Review flagged values<br/>click page link, confirm or fix"]:::human
    M["5 · Stress model<br/>up to 12 scenarios + Querverbund run<br/>(+ bank view)"]:::code
    D["6 · Dashboard<br/>breach year · capital need · peers<br/>every number → source page"]:::code
    W["6b · What-if (optional)<br/>enter own capex plan or transfer%"]:::human
    B["7 · Council memo (optional)<br/>LLM drafts plain-language brief<br/>number check: every figure must exist in results"]:::ai
    A["8 · Decide & act<br/>transfer policy · shareholder loan<br/>apply to funding programmes"]:::human
    Y["9 · Yearly refresh"]:::agent

    T --> S --> C --> P --> X --> K
    K -- "passes" --> M
    K -- "flagged" --> R --> M
    R -. "corrections improve prompt" .-> X
    M --> D --> W --> M
    D --> B --> A
    A --> Y --> C

    classDef human fill:#FDE7C8,stroke:#B26B00,color:#000;
    classDef ai fill:#DDE8FF,stroke:#2F5BB7,color:#000;
    classDef agent fill:#E6DDFB,stroke:#6A45B5,color:#000;
    classDef code fill:#DDF2E3,stroke:#2E7D4F,color:#000;
```

Legend: orange = human · blue = AI (LLM call) · purple = agent/skill (batch job) · green = deterministic code.

## Step by step

| # | Step | Who / what runs it | What the user sees | Built for submission? |
|---|---|---|---|---|
| 0 | **Trigger:** new annual reports (usually mid-year), budget season, the Stadtwerk asks for capital or a lower transfer | Human | – | Concept |
| 1 | **Pick the Stadtwerk** from the list (14 sampled utilities as of 5 Dec) or upload its report | Human | Search box / list | List: yes · upload: future |
| 2 | **Collect reports:** find, download, log URL/year/file | Agent – *stadtwerke-report-check* skill (Step 1) | Source list with links | Yes (run by you) |
| 3a | **Page finder:** keep only balance sheet, cash flow, P&L, forecast pages | Code | – | Yes |
| 3b | **Extract figures** into fixed JSON with page and exact label | AI – LLM with prompt v2.1 (Claude Haiku 5.5) | – | Yes |
| 4a | **Automatic checks:** assets = equity + liabilities; own vs stated equity ratio (> 0.5 pp flagged) | Code | Green / flagged per field | Yes |
| 4b | **Human review** of flagged values; corrections logged and feed the next prompt version | Human | Page link next to each value | Yes (by you) |
| 5 | **Stress model:** yearly projection, capex plan / 1.5× / 2× / 3× × 3 owner policies (status quo, full retention, no injections), Querverbund stress where the data allow it; net debt / EBITDA as bank view | Code | – | Yes |
| 6 | **Dashboard:** heatmap of breach years, own utility vs peers, capital needed to stay ≥ 25%, source link for every number | Code | Main screen | Yes (simple) |
| 6b | **What-if:** the owner enters its own investment plan (*Wirtschaftsplan*) or transfer% – it knows these better than any public report | Human → code | Sliders / input fields | Nice-to-have |
| 7 | **Council memo:** LLM writes a 1-page plain-language brief from the computed results only; a code check rejects the memo if it contains a number not in the results | AI + code guard, human edits | Draft memo | Optional extension |
| 8 | **Decide & act:** keep or cut the transfer, give a subordinated shareholder loan, apply to state or federal programmes | Human (outside the tool) | – | Concept |
| 9 | **Yearly refresh:** rerun steps 2–6 when new reports appear; track extraction accuracy over time | Agent + code | "Updated for FY 2025" | Concept |

## Where AI adds value (for the AI-workflow section)
1. **Scale:** the 14 sampled reports have 9 to 47 pages each (about 400 in total). Hand-labelling the first 2 took about 1.5 hours, so reading all of them by hand, and again every year, would take days; AI extraction with page references made this view possible for one person in two weeks. (Larger providers such as DKB and BDO already have their own databases.)
2. **Traceability:** asking for page + exact label per value turns the AI output into something a human can check in seconds.
3. **Communication (optional):** the memo turns model output into something a council member can read – but only with numbers that the code produced.

## Where AI is deliberately *not* used
- The stress model and all ratios: deterministic code, so every result can be reproduced and audited.
- The final decision: always the city.

## References

No external sources are cited in this document. The model behind step 5 is specified in `docs/model_spec.md`, which lists its sources.
