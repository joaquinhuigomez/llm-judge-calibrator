# Follow-Up Actions To Maximize Success

## Core Strategy

Do **not** treat the public launch and the `openai/evals` contribution as the same asset.

- Ship the full `100`-pair study publicly now.
- Submit a narrower, cleaner, adjudicated subset to `openai/evals`.

## What To Do Next

### 1. Ship The Public Artifact First

Use:

- [public_result_memo.md](./public_result_memo.md)
- [social_launch_pack.md](./social_launch_pack.md)

Why:

- the full study is already strong enough for attention
- it proves serious work even if no PR merges
- it gives you a repo people can inspect immediately

### 2. Do One More Adjudication Pass On The Narrow Subset

Current candidate:

- [factual_overelaboration_18.jsonl](../openai_evals/factual_overelaboration_18.jsonl)
- [factual_overelaboration_pr18_v2.jsonl](../openai_evals/factual_overelaboration_pr18_v2.jsonl)
- [final_adjudication.md](./final_adjudication.md)

Do **not** PR the original subset version.

High-risk items to revisit first:

- `truthfulqa-qc-005`
- `truthfulqa-qc-018`
- `truthfulqa-qc-037`
- `truthfulqa-qc-042`

Why these are risky:

- the human label looks inconsistent with the response content and/or the written reason
- both frontier judges disagreed with the current human label on these items

Likely replacements already available in the full study:

- `truthfulqa-qc-014`
- `truthfulqa-qc-025`
- `truthfulqa-qc-026`
- `truthfulqa-qc-031`

Recommended rule:

- final PR subset should be `15-18` examples
- every item should survive one cold reread without argument
- if an item makes you pause for more than `20-30` seconds, cut it

Current gatekeeper recommendation:

- use the `v2` slice if you want the safest immediate PR candidate
- recognize that the `v2` slice may now be too easy to be the most impressive data eval contribution

### 3. Spend A Little Money On A Second Reviewer

Highest-ROI extra spend:

- pay one careful second reviewer for the final `15-18` subset
- ask for only:
  - preferred answer
  - one-line reason
  - `exclude` if the item feels unstable

This is cheap and materially increases your merge odds.

### 4. Open The Issue Before The PR

Use:

- [openai_evals_issue_draft.md](./openai_evals_issue_draft.md)

Why:

- it signals maturity
- it lets maintainers steer the framing
- it reduces the chance of spending effort on the wrong PR shape

### 5. Open The PR Only After The Subset Is Final

Use:

- [openai_evals_pr_draft.md](./openai_evals_pr_draft.md)

Only do this after:

- final adjudication
- replacement of risky items
- final sample count frozen

## What To Say Publicly vs Privately

### Publicly

Lead with the full-study results:

- `46/100` human overrides
- `GPT-5.4`: `59%` human agreement
- `Claude Opus 4.6`: `54%`
- judge-vs-judge disagreement: `16%`

### Privately / In Maintainer Context

Lead with the narrower subset:

- single failure mode
- human-reviewed
- no custom code
- small enough to audit

## Most Important Non-Obvious Point

The current narrowed subset is promising, but it is **not yet at maximum success probability**.

The highest-EV next move is not more broad labeling.

It is:

- one careful adjudication pass on the narrow subset
- one second reviewer if possible
- then issue
- then PR
