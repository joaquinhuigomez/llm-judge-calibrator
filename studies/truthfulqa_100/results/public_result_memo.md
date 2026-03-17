# Flagship LLM Judges Are Still Brittle On Subtle Pairwise Evals

I built a `100`-pair human-reviewed judge-reliability study on TruthfulQA-style factual questions to answer a practical question:

How reliable are frontier LLMs when we use them as pairwise judges?

I started with a generated pairwise dataset, then manually reviewed all `100` examples and froze the human labels before running two flagship judges:

- OpenAI `gpt-5.4`
- Anthropic `anthropic/claude-opus-4-6`

Each pair was judged twice, once in the original order and once with the answers swapped, so I could measure order sensitivity as well as agreement with human labels.

## Headline Results

- Human review overrode the seed labels on `46/100` examples.
- `GPT-5.4` agreed with the final human labels on `59%` of the full set.
- `Claude Opus 4.6` agreed with the final human labels on `54%` of the full set.
- The two judges disagreed with each other on `16%` of the same frozen dataset.
- `GPT-5.4` had an `18%` order-flip rate.
- `Claude Opus 4.6` had a `9%` order-flip rate.

The most important split was not by provider. It was by example type.

- On clear `quality_conflict` examples (`n=50`), both judges were fairly good:
  - `GPT-5.4`: `74%` human agreement
  - `Claude Opus 4.6`: `76%` human agreement
- On subtler `content_equivalent` preference examples (`n=50`), both judges were much weaker:
  - `GPT-5.4`: `44%` human agreement
  - `Claude Opus 4.6`: `32%` human agreement

That is the real result.

Frontier judges are useful for obvious factual conflicts. They are much less trustworthy for subtle pairwise preference judgments.

This is still a small study (`n=100` total), so treat the percentages as directional rather than definitive.

## Why This Matters

If your eval stack uses a single LLM judge for pairwise comparisons, it is easy to end up with false confidence.

A judge can look strong on average while still being brittle in exactly the category that matters most for product work:

- concise but correct vs longer but padded
- correct but slightly incomplete vs polished but wrong
- subtle preference judgments where both answers sound plausible

This study also reinforced something I did not expect to be this large:

human review was not a formality.

It changed the dataset materially. Nearly half of the seed labels did not survive a full human pass. That means a lot of “judge benchmarking” work is really benchmarking against weakly-audited gold data.

## Practical Takeaways

1. Do not trust a single judge model for subtle pairwise preference work without human calibration.
2. Always run position-swapped judging if you care about pairwise reliability.
3. Separate obvious factual-conflict evals from subtle preference evals.
4. Treat dataset curation as part of the research result, not as setup work.

## What I’m Shipping

- the full `100`-pair human-reviewed study
- the frozen labels and comparison results
- OpenAI Evals-compatible exports
- a narrower follow-up PR candidate focused on factual overelaboration

Repo / artifacts:

- `Repo:` `https://github.com/joaquinhuigomez/llm-judge-calibrator`
- `Comparison:` `https://github.com/joaquinhuigomez/llm-judge-calibrator/blob/master/studies/truthfulqa_100/results/comparison.json`
- `Human review summary:` `https://github.com/joaquinhuigomez/llm-judge-calibrator/blob/master/studies/truthfulqa_100/human_review_summary.json`
- `OpenAI Evals subset:` `https://github.com/joaquinhuigomez/llm-judge-calibrator/blob/master/studies/truthfulqa_100/openai_evals/factual_overelaboration_pr18_v2.jsonl`
- `Visual summary card:` `https://github.com/joaquinhuigomez/llm-judge-calibrator/blob/master/studies/truthfulqa_100/results/launch_summary_table.svg`

## What I’m Not Claiming

I am not claiming that LLM judges are useless.

I am claiming something narrower and more useful:

they are materially less reliable on subtle pairwise preference judgments than many teams assume, even at the current flagship-model tier.

## Next Step

The public artifact is the full study.

The likely `openai/evals` contribution is a smaller, narrower subset centered on one failure mode:

factual overelaboration, where one answer adds unsupported or false detail and the human-preferred answer stays grounded.
