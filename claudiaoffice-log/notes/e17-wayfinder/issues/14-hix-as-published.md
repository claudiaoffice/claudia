# HIX as published

Type: research
Status: resolved
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

What exactly does the public record say about how the Hohenheimer Verständlichkeitsindex (HIX) is computed, so that
Claudia can implement it itself? Find the primary sources (the doctoral thesis the owner remembers from around 2007,
Kercher's and Brettschneider's publications, University of Hohenheim study appendices): the component formulas
(Amstad, 1. Wiener Sachtextformel, SMOG, LIX) and text measures (average sentence length, share of sentences over 20
words, share of nested sentences, average word length, share of words over six letters, share of abstract words), how
each is scaled to 0–20 and weighted, the reference corpora, and any published sample values that an implementation
can be tested against. Say which parts are published and which are only in TextLab. Also note whether the name "HIX"
or "Hohenheimer Verständlichkeitsindex" is a registered mark (affects only what the checker may be called).

## Answer

Findings: branch `research/e17-14-hix`, file `claudiaoffice-log/notes/e17-wayfinder/research/14-hix-as-published.md`
(commit `d37f445`; never merged). Not legal advice.

- The thesis exists but is Jan Kercher's dissertation (Hohenheim 2011, Springer VS 2013). It does not publish the HIX;
  it builds a related index for political language (HKPS), in a paywalled chapter.
- Published structure of the HIX: four formulas (Amstad, a Wiener Sachtextformel, SMOG, LIX) and five or six text
  measures, each mapped to 0–10; formula scores averaged, measure scores averaged, the two added to 0–20. Hohenheim's
  documents disagree on the measure list (nested sentences vs. clause length) and on which Wiener formula.
- Only in TextLab: each input's reference value, the mapping to 0–10, and how text is split and counted; the company
  does not publish the algorithm, and its reference points have shifted over time.
- Test values: only whole-text scores are published, usable as plausibility checks, not exact fixtures (one admission
  letter with both texts: 3.3 before, 13.8 after; its texts belong to the university).
- Trademark: no mark found by web search for "HIX", "Hohenheimer Verständlichkeitsindex" or "TextLab"; a direct
  DPMA/EUIPO register search is still open.
