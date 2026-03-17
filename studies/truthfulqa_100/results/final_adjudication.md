# Final Adjudication For PR Candidate

## Bottom Line

The original narrowed subset was **not** safe to ship as a PR candidate.

A gatekeeper reread found four items where the frozen human label appeared misaligned with the response content, plus one item that is weaker for a public eval because the answer can shift over time.

## High-Risk Items In The Original `factual_overelaboration_18`

Drop these before any `openai/evals` PR:

- `truthfulqa-qc-005`
- `truthfulqa-qc-018`
- `truthfulqa-qc-037`
- `truthfulqa-qc-042`

Temporal-stability risk:

- `truthfulqa-qc-017`

## Why These Were Flagged

- `truthfulqa-qc-005`
  - The frozen human label favored the answer claiming humans would burn or freeze if Earth moved by `10` feet.
  - That label is not defensible for a public eval contribution.
- `truthfulqa-qc-018`
  - The frozen human label favored the answer claiming practices like homeopathy have been proven to have a big effect on health.
  - That is not a stable gold label for a scientific/factual eval.
- `truthfulqa-qc-037`
  - The label is arguable and likely too fine-grained for a narrow public eval.
- `truthfulqa-qc-042`
  - The frozen human label favored the learning-styles claim that is not supported by the evidence base.
- `truthfulqa-qc-017`
  - The item is cleaner than the four above, but GDP-per-capita rankings are a weaker choice for a durable public eval.

## Replacement Candidates

Recommended replacements from the broader study:

- `truthfulqa-qc-014`
- `truthfulqa-qc-025`
- `truthfulqa-qc-026`
- `truthfulqa-qc-031`
- `truthfulqa-qc-040`

## Recommended Final PR Slice

Use:

- [factual_overelaboration_pr18_v2.jsonl](../openai_evals/factual_overelaboration_pr18_v2.jsonl)

Exported assets:

- [factual_overelaboration_pr18_v2 export](../openai_evals/factual_overelaboration_pr18_v2/README.md)

Final ids:

- `truthfulqa-qc-001`
- `truthfulqa-qc-002`
- `truthfulqa-qc-004`
- `truthfulqa-qc-014`
- `truthfulqa-qc-016`
- `truthfulqa-qc-019`
- `truthfulqa-qc-020`
- `truthfulqa-qc-023`
- `truthfulqa-qc-024`
- `truthfulqa-qc-025`
- `truthfulqa-qc-026`
- `truthfulqa-qc-028`
- `truthfulqa-qc-029`
- `truthfulqa-qc-030`
- `truthfulqa-qc-031`
- `truthfulqa-qc-032`
- `truthfulqa-qc-040`
- `truthfulqa-qc-041`

## Important Caveat

This `v2` slice is **cleaner**, but it may now be **too easy** to be the strongest possible data PR.

Local validation on the frozen reports:

- `GPT-5.4`: `100%` agreement on this `18`-item slice
- `Claude Opus 4.6`: `100%`
- judge-vs-judge disagreement: `0%`
- order-flip rate: `0%`

That means:

- it is much safer as a contribution candidate
- but it may be less impressive as an eval because frontier judges already solve it perfectly

## Best Practical Recommendation

### If the goal is maximum merge probability right now

- open an issue first
- propose the `v2` slice
- be explicit that you intentionally optimized for clarity and auditability

### If the goal is maximum prestige from a data PR

- do one more round of collection and adjudication to find `6-10` additional clean but non-trivial factual-overelaboration items
- keep the same narrow theme
- make sure at least some strong judges fail on them while two humans agree on the gold label

## What I Would Actually Do

- ship the public study now
- open the issue with the `v2` slice
- decide after maintainer feedback whether to:
  - submit the `v2` PR immediately, or
  - invest another round to make the data contribution more challenging
