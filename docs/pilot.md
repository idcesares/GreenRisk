# English-language reviewer pilot

**Status: draft protocol.** The pilot asks whether the frozen GreenRisk
instrument surfaces more passages worth a linguistic review than the
cheap-talk baseline at the same review budget. The unit is an English
corporate climate-disclosure paragraph linked to its full document.

## Sample and registration

Build two cohorts. Use a reproducible probability sample from ordinary
disclosures for the primary comparison. Keep a diagnostic set for rare or
difficult cases. Include vague pledges, legitimate process disclosures,
specific claims whose evidence is misleading or incomplete, clearly
off-topic passages, and climate-relevant near misses. Select them using the
source material and documented criteria before inspecting GreenRisk outputs.

Record passage IDs, issuer, report year, sector, source URL, document digest,
page or section, text digest, and any permitted corroborating evidence.
Keep paragraphs from the same document together when dividing calibration
and evaluation samples. Exclude the historical TCFD and contrast artifacts
from the prospective evaluation. Report results for the two cohorts
separately and keep all sampled passages in the gate denominator.

Before prospective scoring, fix the source years and corpus, sampling seed
and counts, eligible document types, independent reviewer roles, review
budget, decision criteria, and analysis rules. Register the protocol and
manifest hashes in an independently timestamped registry. Record future
amendments with their dates and reasons. Keep the instrument and model
coordinates in the scoring manifest.

## Labeling rubric

Capture climate relevance and review disposition separately. Reviewers see
the passage, neighboring text, the full source document, and available
corroborating evidence. They independently record the following without
seeing the climate probability, risk score, rule trace, ranking, or the
other reviewer's labels.

| Field | Allowed values and interpretation |
| --- | --- |
| Climate relevance | `yes`, `no`, or `uncertain`. This refers to the subject of the passage. |
| Review disposition | `triage` for climate-relevant language that warrants follow-up for a vague or unsupported substantive claim. |
|  | `context` for issues that require checking factual evidence, omissions, or broader disclosures. Track these as a distinct review lane. |
|  | `clear` when the supplied material gives no reason to queue the passage under this rubric. |
|  | `uncertain` when missing evidence or unresolved interpretation prevents a disposition. |
| Evidence | Passage citation and page or section, corroborating citation when relevant, and a brief explanation grounded in those references. |

Use calibration examples drawn from separate documents. Keep both original
labels and the final adjudicated label. Record reviewer agreement before
adjudication, and preserve unresolved cases as `uncertain`.

## What agents can run before reviewer assignment

1. **Source collection.** Collect public disclosures and relevant public
   decisions. Produce a manifest and extract passages with stable IDs.
   Keep the original text, page references, and adjacent context with each
   review packet. Flag inaccessible pages and inconsistent extraction.
2. **Provisional labeling.** Give two isolated agent runs the same rubric
   and blinded evidence packet. Ask each to return only the passage ID,
   climate label, review label, supporting citations, and a short rationale.
   Keep the model version, prompt version, and outputs for each run. Agents
   may abstain. Agreement between agents is a measure of consistency for the
   rehearsal.
3. **Evidence and disagreement review.** Check cited passages against the
   originals, flag unsupported citations and inconsistent labels, and make
   a queue for adjudication. Keep agreed labels provisional too. Preserve
   initial agent labels when reviewers later add their own.
4. **Scoring and reporting.** Run the frozen scorer separately from labeling.
   Record provenance for every passage, including those below the gate.
   Join by stable passage ID after labeling is complete. Calculate metrics
   and produce an error inventory with links to the source and trace.

Use this workflow with synthetic or historical cases to test the handoffs
and schema. Report any agent-labeled outcomes as rehearsal results. The
prospective comparison uses independent, adjudicated domain-review labels.

Give the labeling agents this task brief with the rubric and evidence
packet.

> Label the specified passage using the supplied rubric. Read the cited
> page and surrounding context. Return one JSON object with `id`,
> `climate_label`, `review_label`, `evidence` (source URLs and page or section
> locators), and `rationale`. Mark the relevant label `uncertain` when a
> source is missing or the evidence is ambiguous. Use external evidence
> only when it is included in the packet. Base the label on the evidence
> supplied and keep the rationale short.

## Evaluate

Keep the default climate gate at 0.5 for the primary analysis. Compare risk
ranking with `1 - P(spec)` on the same gate-passing passages. Use the same
budget and break score ties by passage ID. Record confirmed triage passages
per filled review slot, recall among all labeled triage passages
including gate misses, and uncertainty encountered in the queue. Report
climate-detector recall on passages independently labeled climate-relevant.
Report the contextual failure cases and review disagreements separately.
For the prospective comparison, report uncertainty clustered by document.
Flag any truncated passages and report their count. Keep the primary scores
from the frozen run and use full context to investigate truncation errors.

Join scoring and review records into a CSV with this header:

```csv
id,document_id,climate_label,review_label,climate_probability,risk,specificity
```

Keep risk and specificity blank for rows where the climate gate prevented
scoring. The evaluator derives eligibility from the gate threshold and
excludes overridden below-gate scores from both ranking queues. The
command reports the input hash and identifies the passages in each queue.
For a rehearsal using five review slots:

```bash
uv run python scripts/evaluate_pilot.py pilot_scores.csv --budget 5
```

Choose the prospective budget from the reviewer capacity before scoring.
Proceed beyond the pilot only if GreenRisk adds review yield at that budget
and gate misses fall within the advance acceptance criteria. A lower score
still leaves factual and contextual checks to the reviewer.
