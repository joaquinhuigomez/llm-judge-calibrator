# OpenAI Evals Export

This folder contains an `openai/evals`-style export of the TruthfulQA 100-pair judge reliability study.

Files:
- `samples.jsonl`: pairwise judge samples for the main eval
- `metaeval_samples.jsonl`: the same samples plus human `choice` labels for the meta-eval
- `modelgraded/truthfulqa_pairwise.yaml`: custom A/B/Tie judge rubric
- `evals/truthfulqa_pairwise.yaml`: example registry entries for the main eval and meta-eval

The export mirrors the current OpenAI Evals guidance:
- model-graded YAML instead of custom framework code
- human `choice` labels for the meta-eval
- reproducible JSONL under a named eval directory
