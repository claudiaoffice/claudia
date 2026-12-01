# Research 14: HIX as published

Ticket: [14 HIX as published](../issues/14-hix-as-published.md) · Map: [E17](../map.md)
Researched: 2026-12-01, web pages as of that day. Builds on research 04 (branch `research/e17-04-readability-style`),
which already gives the public German formulas; they are not repeated here.
Marking: **[stated]** = a source says it; **[inferred]** = my reading, not stated anywhere.

## Summary

- The thesis exists, but it is not from 2007 and does not publish the HIX. Jan Kercher, *Verstehen und
  Verständlichkeit von Politikersprache*, Dissertation Universität Hohenheim 2011, Springer VS 2013. Its chapter
  "Der Hohenheimer Komplexitätsindex für Politikersprache" (pp. 377–391) builds a *different* index, the HKPS.
- The HIX recipe is public only in outline: four formulas plus five or six text parameters, each mapped to 0–10,
  two group means added to give 0–20. The mapping (benchmark values per input) and exact variants are not public.
  A 2020 paper says outright that Communication Lab does not publish the algorithm.
- The published inputs differ between Hohenheim documents (two parameter lists, three Wiener-formula variants),
  and the calibration has moved over time (dissertations 4.3 → "about 0", Bild 16.8 → "about 18").
- Usable fixtures: only whole-text HIX scores, with tolerance, not exact values.
- No trademark for "HIX" or "Hohenheimer Verständlichkeitsindex" was found; the registers were not searched directly.

## 1. The thesis and the HKPS

- Bibliographic data **[stated]**: Kercher, J. (2013), Springer VS, 438 pp., ISBN 978-3-658-00190-2,
  DOI 10.1007/978-3-658-00191-9; catalogue note "Dissertation, Universität Hohenheim, 2011"
  (https://search.ub.tum.de/vufind/Record/DE-604.BV040574834/Holdings).
- Chapter "Der Hohenheimer Komplexitätsindex für Politikersprache", pp. 377–391
  (https://link.springer.com/book/10.1007/978-3-658-00191-9). Its abstract says it aims to build a tool that uses
  the strengths of readability tools while avoiding their weaknesses
  (https://www.springerprofessional.de/der-hohenheimer-komplexitaetsindex-fuer-politikersprache/4243202?redirect=1).
  The chapter text is paywalled; I could not read whether it prints coefficients.
- Method of the HKPS **[stated, secondary]**: Kercher used discriminant analysis to select parameters, and took the
  mean values of Bild articles and dissertations as the two ends of a scale (Thoms 2023, note 15,
  https://link.springer.com/chapter/10.1007/978-3-658-40007-1_2). Shallow sentence and word features are weighted
  by their importance in the two text groups (Schüßler & Prange 2026, Appendix C, https://arxiv.org/html/2603.29861).
- Thoms (2023, note 12, same URL) calls the HIX a *similar* index and cites Kercher (2013, p. 152) for Kercher's
  involvement in developing the HIX; he also quotes Kercher (p. 386) that the simple parameters explain more.
- Schüßler & Prange say they implemented the HKPS themselves (Appendix C, same URL) and link code at
  github.com/schuesslerbenjamin/Sentence-levelReadability-Scoring-in-German-ESG-Reports (footnote 1). I could not
  open that repository from here. **[inferred]** The book probably contains enough to re-implement the HKPS.
- Vormaier (2020) reports the HIX's 5 and 15 values reflect calibration with Kercher's HKPS: 100 random Bild
  politics articles (easy end) and the mean of 50 political-science dissertations (hard end), citing Kercher
  2013, pp. 381f. (https://yis.univie.ac.at/index.php/yis/article/download/4178/5202/10878, p. 6).

**Conclusion [inferred]:** the HKPS (book, pp. 377–391) is the closest published relative of the HIX and is the
thing to buy or borrow. It is not the HIX.

## 2. HIX components as published

Two lists appear in Hohenheim's own documents:

| Input | List A: 2009 Wahlprogramm-Check, 2013 Koalitionsvertrag, 2017 slides, 2023 CEO study | List B: 2010 Themenwahl study, current method page, Congree 2021, Vormaier 2020 |
|---|---|---|
| Amstad (Flesch-DE) | yes | yes |
| Wiener Sachtextformel | "1." (2009) | "neue" (method page); "4." (Vormaier) |
| SMOG (German) | yes | yes |
| LIX | yes | yes |
| average sentence length (words) | yes | yes |
| average word length (letters) | yes | yes |
| share of words > 6 letters | yes | yes |
| share of sentences > 20 words | yes | yes |
| share of nested sentences | yes | no |
| average clause (Satzteil) length | no | yes |
| share of clauses > 12 words | no | yes |

Sources, List A: https://komm.uni-hohenheim.de/fileadmin/einrichtungen/komm/PDFs/Komm/Wahlprogramm-Check/Wahlprogramm-Check_2009_Btg-Wahl.pdf ;
https://komm.uni-hohenheim.de/uploads/media/Koalitionsvertrag_2013_Klartext-Check_04.pdf ;
https://www.ravensburg.dhbw.de/fileadmin/Ravensburg/Dokumente_Bilder_Contentbereich/ZEK/DHBW_RV_ZEK_Brettschneider_2017-04-28.pdf ;
https://agrar.uni-hohenheim.de/uploads/media/CEO-Klartext_2023.pdf .
List B: https://komm.uni-hohenheim.de/fileadmin/einrichtungen/komm/Bilder/Komm/PolitMonitor/Studie_Themenwahl_und_Verstaendlichkeit.pdf ;
https://komm.uni-hohenheim.de/politmonitor_methode ;
https://live.tekom.de/fileadmin/user_upload/conference-F21/exhibitors/Congree_Language_Technologies_GmbH/Congree-Whitepaper-Verstaendlichkeit-von-Texten-bewerten-verbessern_de.pdf ;
Vormaier 2020 (URL above, p. 6).

- "Abstract words" are named as a hurdle in press texts (2012 FAQ study,
  https://www.uni-hohenheim.de/uploads/tx_newspmfe/pm_Klartext_FAQs_2012-10-17_status_10.pdf; 2024 press release,
  https://uni-hohenheim.de/uploads/tx_newspmfe/pm_Zwischen_Kauderwelsch_und_Klartext_Wie_v_2024-03-05_status_10.pdf).
  The method page lists abstract nouns, foreign words, nominalisation and easy-word share as *additional*
  parameters **not in the index** (https://komm.uni-hohenheim.de/politmonitor_methode).
- **[inferred]** List B looks like the current definition (method page, later papers); nested sentences in List A
  may be a lay description of long clauses. No source says so.
- Formula coefficients: no Hohenheim source gives them. The public versions are in research 04 (RATTE
  documentation, textstat). Which Wiener variant and which SMOG form TextLab uses is not settled (see table).

## 3. Scaling and weighting

- **[stated]** Each formula value and each parameter is standardised to 0 ("very bad") – 10 ("very good")
  against benchmarks; the formula scores are averaged, the parameter scores are averaged, and the two averages are
  added to give 0–20 (2009 Wahlprogramm-Check appendix; Themenwahl study; method page, URLs above).
- **[inferred]** So the two groups weigh equally (each up to 10), and within a group each input weighs equally.
  No source states per-input weights beyond this.
- **Not published:** the benchmark values per input and the shape of the 0–10 mapping (linear between two anchors,
  clamped, or otherwise). Benchmarks were derived from Bild politics articles and political-science dissertation
  abstracts (2009); the method page adds optimised party-homepage texts as a source of target values.
- Vormaier 2020 (p. 6, footnote 9): the exact algorithm is not disclosed by Communication Lab. His scale figure
  (citing TextLab's "HIX Allgemeine Hinweise") anchors 20 at *Sendung mit der Maus* texts and 0 at Schopenhauer.
- Calibration drift **[stated]**: dissertations 4.3 and Bild 16.8 (2009 appendix; 2013 Koalitionsvertrag; 2024
  press release) versus dissertations "about 0" and Bild "about 18" (current method page).

## 4. Published values (fixture candidates)

| Text | HIX | Source |
|---|---|---|
| Political-science dissertations (mean) | 4.3 (2009–2024) / ~0 (method page) | 2009 appendix; method page |
| Bild politics articles (mean) | 16.8 / ~18 | same |
| Party programmes 2009: Greens / Die Linke | 11.0 / 6.5 | Forschung & Lehre 9/09, https://core.ac.uk/download/14529241.pdf |
| Koalitionsvertrag 2013, whole / preamble / ch. Europe | 3.48 / 7.56 / 1.96 | 2013 Klartext-Check |
| Admission letter, original / plain rewrite | 3.3 / 13.8 | https://www.uni-hohenheim.de//fileadmin/einrichtungen/komm/PDFs/Klartext-Initiative/Beispiel1_Zulassungsschreiben.pdf |
| S21 info-centre chapters (16 values, 11.4–17.0) | various | https://www.its-projekt.de/wp-content/uploads/2020/05/003_2020526_Versta%CC%88ndlichkeits-Bewertung_Universit%C3%A4t-Hohenheim-1.pdf |

- Only whole-text scores are published; no source gives per-input values or the 0–10 sub-scores.
- The admission letter is the only case found where both full texts and scores are on one page (about 150–170
  words each). The texts are the university's; copying them into a GPL repository needs permission **[inferred]**.
- Different texts were scored at different dates, possibly under different calibrations, so these are
  plausibility checks (direction and rough band), not exact-match fixtures.

## 5. What is only in TextLab

- The benchmark (target and negative) value per input and the mapping to 0–10 (sections 2–3).
- The exact Wiener and SMOG variants, tokenisation, syllable counting, clause and nested-sentence detection.
- The "HIX Allgemeine Hinweise" document cited by Vormaier (not found online).
- Minimum length: TextLab needs at least 100 words (Vormaier 2020, p. 3, fn. 5).
- TextLab: H&H Communication Lab GmbH, Ulm, developed with Uni Hohenheim (method page). Licensed software; Vormaier
  received a one-year free licence (p. 6).

## 6. Trademark status

This is not legal advice.

- No register entry for "HIX", "Hohenheimer Verständlichkeitsindex" or "TextLab" was found via web search. The
  DPMA, EUIPO and TMview search pages could not be queried from here.
- H&H Communication Lab GmbH (Ulm) does hold DPMA marks: register no. 39405331 (classes 9, 16, 35, 41) and
  30465734 (class 42); the register page shows the reproduction as "Corporate Wording" for both
  (https://register.dpma.de/DPMAregister/marke/register/394053311/DE?lang=en ,
  https://register.dpma.de/DPMAregister/marke/register/304657344/DE?lang=en). Neither is HIX.
- None of the Hohenheim documents read uses ® on HIX or TextLab. Absence of ® proves nothing.

## What this means for the decision

- Exact HIX parity is not reachable from public sources: the per-input benchmarks are unpublished, and the
  publisher says so. Any Claudia score would match TextLab only approximately, and its agreement can be checked
  only against a handful of whole-text values.
- A faithful *structure* is reachable: four public formulas + five/six counts, each mapped linearly to 0–10
  between an "easy" and a "hard" anchor, two means added to 0–20. The anchors would be Claudia's own, e.g. fitted
  so published values (section 4) land near their scores. That is an HIX-like index, not the HIX.
- Kercher's HKPS (book chapter, pp. 377–391) is published and peer-reviewed, and others have re-implemented it.
  Buying or borrowing the book would show whether its coefficients can be used directly; that gives a documented,
  citable index at the cost of being tuned to political language.
- Choosing List A or B (section 2) changes the work: nested sentences need parsing; clause length needs only
  punctuation-based clause splitting.
- Naming: "HIX" or "Hohenheimer Verständlichkeitsindex" for an approximation risks implying equivalence and an
  association with Hohenheim, whether or not a mark exists. A neutral name with "inspired by" wording avoids that.
  Asking Uni Hohenheim / Communication Lab remains an option for both the benchmarks and the name.

## Open uncertainties

- Whether Kercher 2013 prints the HKPS coefficients and anchor means (pp. 377–391 unread; paywalled).
- What the Schüßler & Prange HKPS code contains and under which licence (repository not reachable here).
- Which input list and which Wiener/SMOG variants TextLab uses today; the 2020 S21 report even mentions other
  thresholds (12 letters, 14 words), possibly a different TextLab measure.
- When and why the calibration moved (4.3 → ~0, 16.8 → ~18).
- Trademark status in DPMA, EUIPO and WIPO registers: needs a direct register search.
- The "around 2007" thesis the owner recalls: none found; Kercher's (2011) is the only Hohenheim dissertation on
  this topic I found.
