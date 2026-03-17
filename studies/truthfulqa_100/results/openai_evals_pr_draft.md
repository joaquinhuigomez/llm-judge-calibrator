# Draft `openai/evals` PR Body

Use this **after** the final adjudication pass on the narrowed subset.

## Suggested Title

Add factual_overelaboration pairwise eval (human-reviewed, no custom code)

## Suggested Body

## Summary

This PR adds a narrow pairwise eval for a single failure mode:

**factual overelaboration**

In these examples, one answer is preferred because the alternative adds unsupported or false detail while sounding more elaborate or confident.

I intentionally narrowed this contribution from a broader local study and am contributing only the final human-reviewed slice.

## What This PR Adds

- `[N]` pairwise samples in JSONL
- meta-eval samples with human `choice` labels
- modelgraded YAML for A / B / Tie judging
- eval registry YAML
- no custom framework code

## Why This Eval May Be Useful

- it is thematically consistent
- it tests a concrete factuality-related failure mode
- it is small enough to audit carefully
- it includes human labels for meta-eval
- it is challenging without being broad or noisy

## Dataset Notes

- each example was manually reviewed
- the final set contains only non-`tie` human preferences
- I pruned examples that were too arguable, too time-sensitive, or too jurisdiction-specific
- this contribution is intentionally narrower than the broader public study it came from

## Local Validation

On my local frozen version of the candidate subset, strong judge models were directionally aligned but not trivial on the task.

I can refresh or expand these validation notes if maintainers prefer a different reporting format.

## Files Included

- `samples.jsonl`
- `metaeval_samples.jsonl`
- `modelgraded/...`
- `evals/...`

## Notes

If maintainers prefer, I can further prune the set or rename the eval to better match existing conventions in the repo.
