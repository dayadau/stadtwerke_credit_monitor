# Business model – options (draft by Claude, 6 Dec 2026; Daya chose A + B on 8 Dec 2026)

Why this file: the rubric's Execution criterion asks for a "credible business model",
and report_outline.md (A2) marks it as missing. The chosen version is in `product_documentation.md`, section 4.
All numbers below are **assumptions to state openly**, not researched facts.

## Who pays? Three candidates

| Option | Who pays | What they get | Why they might pay | Main risk |
|---|---|---|---|---|
| **A. Freemium for cities** | City (Beteiligungsmanagement / Kaemmerei) | Free: public heatmap + peer position. Paid: deep dive on *its own* Stadtwerk – enter its own Wirtschaftsplan (business plan), what-if on transfer policy, a council-ready memo | Matches the primary customer; the free view creates demand ("why are we red?") | Cities have record deficits (Destatis, 2026) and slow procurement; may expect it from their auditor for free |
| **B. Licence to programme owners** | State development banks, KfW, municipal associations, state ministries running equity / subordinated-loan programmes | Screening list: which utilities will need capital, when and how much; refreshed yearly | They must target scarce programme money (Dezernat Zukunft et al., 2026 propose shareholder loans); one buyer covers many utilities | Few buyers; long sales cycles; they may build it in-house |
| **C. Data/research licence** | Banks lending to Stadtwerke, consultancies, researchers | The cleaned, page-referenced per-utility dataset + API | Saves analysts hours of reading HGB reports | Data is public, so the value is in cleaning and refresh; low willingness to pay from research |

## Choice (Daya, 8 Dec 2026)
**A + B combined:** keep the per-utility view public and free (fits the
gap claim: no public view of named utilities that looks ahead), and earn money from (A) paid deep dives for
individual cities and (B) yearly licences for programme owners. C is a later add-on.

## Unit economics – rough, state as assumptions
- Cost per utility per yearly refresh: LLM extraction about USD 0.01 per report with Claude Haiku 5.5
  (USD 0.0295 for 3 reports, gold-set run of 6 Dec, results/extraction/summary.csv) + ~15 min human
  check (assumption). So the human check is the real cost, not the AI. For comparison: hand-labelling
  the first 2 reports took about 1.5 h (first-time speed, not a trained analyst's).
- This is the key AI argument: extraction cost per report in cents/euros vs. hours
  of analyst time makes a *public* per-utility view cheap enough for a small project.
  It is not the only way: BDO already has a database of more than 900 utilities.
- Market size (order of magnitude): Agora et al. (2025) count 872 grid-operating
  utilities -> the addressable set for the free map; paying customers are a small subset.

## What would make it credible (next steps)
1. 2–3 conversations with a Beteiligungsmanager or a state programme owner (willingness to pay).
2. Competition, first check done on 8 Dec: DKB (more than 400 utilities, free for its customers) and BDO (more than 900, first report free) already compare single utilities. Next: try both tools. See `product_documentation.md`, section 2.2.

## References

Agora Energiewende, Stiftung Klimaneutralitaet, & Dezernat Zukunft. (2025). *Investitionen in eine zukunftsfaehige Daseinsvorsorge: Von kleinen Stadtwerken bis zum Konzern - wie gelingt die Finanzierung der Energienetze?* https://www.agora-energiewende.de/publikationen/investitionen-in-eine-zukunftsfaehige-daseinsvorsorge

Dezernat Zukunft, Stiftung Klimaneutralitaet, & Agora Energiewende. (2026). *Eigenkapital fuer die Energiewende: Ein "Deutschland-Standard" zur Staerkung der Kapitalbasis oeffentlicher Energieversorger*. https://www.agora-energiewende.de/fileadmin/Partnerpublikationen/2026/Eigenkapital-fuer-die-Energiewende-2026.pdf

Statistisches Bundesamt (Destatis). (2026, April 1). *Kommunen verzeichnen im Jahr 2025 neues Rekorddefizit von 31,9 Milliarden Euro* (Pressemitteilung Nr. 114). https://www.destatis.de/DE/Presse/Pressemitteilungen/2026/04/PD26_114_71137.html
