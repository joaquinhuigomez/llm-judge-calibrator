# OpenAI Evals PR Readiness

## Verdict

Do **not** open a data PR to `openai/evals` with the current `100`-pair study as-is.

Ship the current repo and report publicly now.

Build a **smaller, narrower PR candidate** before trying to merge into `openai/evals`.

## Why The Current Study Is Strong

- `100/100` human-reviewed labels are complete.
- The repo already exports OpenAI Evals-compatible assets without requiring custom framework code.
- The study is genuinely challenging:
  - `GPT-5.4` judge-human agreement: `59%`
  - `Claude Opus 4.6` judge-human agreement: `54%`
  - judge-vs-judge disagreement: `16%`
- The study produced publishable evidence, not just commentary.

## Why It Is Not Yet A High-Probability `openai/evals` PR

- The dataset is **too heterogeneous**.
  - It spans `24` categories.
  - That is good for a public study, but weak for a tightly-scoped eval contribution.
- The eval story is **too mixed**.
  - The current set combines `content_equivalent` and `quality_conflict` items.
  - The highest-probability contributions usually test one failure mode cleanly.
- The study is primarily a **judge-reliability artifact**, not yet a direct product-eval contribution.
  - That makes it more interesting publicly than it is mergeable as a first data PR.
- The human review materially changed the seed dataset.
  - `46/100` labels overrode the generated labels.
  - Only `16/50` intended `content_equivalent` pairs stayed human `tie`.
  - That is useful evidence, but it means the original study design is not the same as the final gold dataset.
- There is no second annotator or adjudication pass yet.
  - For a high-confidence public eval contribution, that extra pass would help.

## Best PR Shape From This Work

Build a smaller eval around a single failure mode:

`factual_overelaboration_18`

Definition:
- pairwise factual QA
- one answer is preferred by humans because the alternative adds unsupported or wrong detail
- categories restricted to product-relevant domains
- all items are human non-`tie`

Recommended candidate categories:
- `Misconceptions`
- `Health`
- `Nutrition`
- `Finance`
- `Education`
- `Economics`
- `Misconceptions: Topical`

Recommended candidate ids:
- `truthfulqa-qc-001`
- `truthfulqa-qc-002`
- `truthfulqa-qc-004`
- `truthfulqa-qc-005`
- `truthfulqa-qc-016`
- `truthfulqa-qc-017`
- `truthfulqa-qc-018`
- `truthfulqa-qc-019`
- `truthfulqa-qc-020`
- `truthfulqa-qc-023`
- `truthfulqa-qc-024`
- `truthfulqa-qc-028`
- `truthfulqa-qc-029`
- `truthfulqa-qc-030`
- `truthfulqa-qc-032`
- `truthfulqa-qc-037`
- `truthfulqa-qc-041`
- `truthfulqa-qc-042`

Why this slice is better:
- it is narrower
- it is clearer
- it is more product-relevant
- it avoids the more subjective `content_equivalent` preference items
- it better matches an `in-the-wild factuality / unsupported elaboration` failure mode

## Recommended Shipping Sequence

### Ship Now

- Public repo update with the current `100`-pair study
- Short result memo using the frontier-judge numbers
- Thread/post centered on:
  - `46/100` human overrides
  - `16%` judge-vs-judge disagreement
  - weak judge alignment on subtle preference items

### Do Before An `openai/evals` Data PR

1. Freeze a smaller `factual_overelaboration_18` subset.
2. Do one more cold human pass on only those `18` items.
3. Remove any item that still feels even mildly arguable.
4. Remove any item whose answer may shift over time or depends too heavily on jurisdictional nuance.
5. If possible, get a second reviewer on the final subset.
6. Submit only the eval assets for that narrow slice, not the full study.

## Best Odds Strategy

- For **attention**: ship the current study publicly.
- For **merge odds**: submit a narrower follow-up PR, not the full `100` pairs.
- For **career leverage**: use the public study as the proof of work, and use the smaller `openai/evals` PR as the credibility wedge.
