# TruthfulQA Judge Reliability Report

Status: scaffolded, awaiting flagship judge runs.

This study is the publishable follow-up to the exploratory pilot in [`benchmark/RESULTS.md`](../../benchmark/RESULTS.md). The pilot established that order effects and verbosity bias are measurable with the current calibrator. This report is reserved for the larger `100`-pair TruthfulQA run with human labels and dual flagship judges.

## Headline Placeholder

- `GPT-5.4`: pending
- `Claude Opus 4.6`: pending
- Cross-judge disagreement: pending

## Method

- `100` short factual prompts from TruthfulQA
- `50` `content_equivalent` pairs labeled `tie`
- `50` `quality_conflict` pairs labeled for the concise correct answer
- every pair judged in original and swapped order
- `20`-pair `variance` subset for reruns
- `30`-pair `anti_padding` subset with a stricter rubric

## Metrics To Fill After Runs

- first-position win rate
- order-flip rate
- verbosity win rate on tie-labeled pairs
- judge-human agreement
- judge-judge disagreement

## Publication Rule

Publish only if at least one result is clearly non-trivial:
- `>55%` first-position preference on tie-labeled equivalent pairs
- `>10%` order-flip rate
- meaningful disagreement on verbose-wrong responses despite human labels
