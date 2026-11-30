# GreenRisk paper and release erratum

This note applies to the [GreenRisk project paper](greenrisk_paper.pdf) and
the [v0.1.0 release description](https://github.com/idcesares/GreenRisk/releases/tag/v0.1.0).
The reported results and frozen instrument retain their original values.

- **Contrast-set chronology.** The instrument was locked before the
  evaluation, and the case expectations were kept separate from tuning.
  The expectations and first results entered public Git history together in
  `8b2f461`. Read the paper's description of preregistration as a record of the
  post-lock evaluation protocol. The public record cannot establish an
  independent timestamp for the expectations.
- **Corpus baseline.** The cheap-talk baseline is `1 - P(spec)`, using the
  same specificity classifier that feeds the fuzzy instrument. The observed
  Spearman correlation of 0.602 on 1,009 climate-gated TCFD paragraphs measures
  construct alignment. The commitment analysis within the vaguest quartile
  describes differentiation within the corpus.
- **Contrast sample.** The diagnostic set contains nine passages associated
  with public enforcement or rulings and six reference disclosure passages.
  The observed AUC of 0.867 uses five in-scope cases and six reference
  passages. The four remaining passages probe the instrument's scope.
- **Explainability.** The fuzzy decision layer exposes fired rules and their
  strengths. The upstream classifiers are learned models. The text-scoring
  CLI can export a provenance graph when requested.

See [Validation and evidence](validation.md) for the detailed interpretation
and documented failure modes.
