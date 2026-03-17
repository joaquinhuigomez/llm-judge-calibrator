# Social Launch Pack

## X One-Post Version

Hand-reviewed `100` pairwise evals (`50` `quality_conflict`, `50` `content_equivalent`), then tested `GPT-5.4` vs `Claude Opus 4.6` as judges.

Human review changed `46/100` seed labels.

On the frozen set:
- `GPT-5.4`: `59%` human agreement
- `Claude Opus 4.6`: `54%`
- judge-vs-judge disagreement: `16%`

By subset:
- `quality_conflict` (`n=50`): `74%` vs `76%`
- `content_equivalent` (`n=50`): `44%` vs `32%`

Small study, so directional not definitive.

Repo: `https://github.com/joaquinhuigomez/llm-judge-calibrator`

## X Reply With Links

Exact API model ids used:
- `gpt-5.4`
- `anthropic/claude-opus-4-6`

Artifacts:
- repo: `https://github.com/joaquinhuigomez/llm-judge-calibrator`
- memo: `https://github.com/joaquinhuigomez/llm-judge-calibrator/blob/master/studies/truthfulqa_100/results/public_result_memo.md`
- comparison: `https://github.com/joaquinhuigomez/llm-judge-calibrator/blob/master/studies/truthfulqa_100/results/comparison.json`
- visual table: `https://github.com/joaquinhuigomez/llm-judge-calibrator/blob/master/studies/truthfulqa_100/results/launch_summary_table.svg`

## X Post Option 1

I built a `100`-pair human-reviewed LLM-as-judge audit on TruthfulQA-style factual questions.

Human review overrode `46%` of the seed labels.

On the frozen set:
- `GPT-5.4`: `59%` human agreement
- `Claude Opus 4.6`: `54%`
- judge-vs-judge disagreement: `16%`

Repo: `https://github.com/joaquinhuigomez/llm-judge-calibrator`

## X Post Option 2

New result: frontier LLM judges are decent on obvious factual conflicts and much weaker on subtle pairwise preferences.

I reviewed `100/100` examples by hand.

`GPT-5.4` agreed with the final human labels `59%` of the time.
`Claude Opus 4.6`: `54%`.

Split by subset:
- `quality_conflict` (`n=50`): `74%` vs `76%`
- `content_equivalent` (`n=50`): `44%` vs `32%`

Small study, directional not definitive.

Full study: `https://github.com/joaquinhuigomez/llm-judge-calibrator`

## X Thread

### Post 1

I built a `100`-pair human-reviewed LLM-as-judge audit on TruthfulQA-style factual questions.

Main result:

- human review overrode `46/100` seed labels
- `GPT-5.4` agreed with humans `59%` of the time
- `Claude Opus 4.6` agreed `54%`
- the two judges disagreed on `16%` of the same frozen set

### Post 2

The useful split was not “which provider won.”

It was this:

- on obvious factual conflicts, both judges were fairly good
- on subtle pairwise preference items, both were much weaker

So the problem is not just model quality. It is eval type.

### Post 3

By pair type:

- `GPT-5.4` human agreement
  - `quality_conflict` (`n=50`): `74%`
  - `content_equivalent` (`n=50`): `44%`
- `Claude Opus 4.6`
  - `quality_conflict` (`n=50`): `76%`
  - `content_equivalent` (`n=50`): `32%`

### Post 4

This changed how I think about judge pipelines.

If you use one LLM judge for subtle pairwise comparisons, you can get false confidence from:

- weak gold data
- order sensitivity
- hidden preferences around brevity vs elaboration
- small-sample overconfidence if you do not show the counts

### Post 5

I’m publishing the full repo, frozen labels, and comparison outputs here:

`https://github.com/joaquinhuigomez/llm-judge-calibrator`

I also extracted a narrower follow-up eval candidate around factual overelaboration for a possible `openai/evals` contribution.

## LinkedIn Version

I built a `100`-pair human-reviewed judge-reliability study to test a simple question: how reliable are frontier LLMs when used as pairwise judges?

I started with a generated TruthfulQA-style dataset, manually reviewed all `100` examples, and then ran both `GPT-5.4` and `Claude Opus 4.6` with order-swapped pairwise judging.

The most important result was not which model “won.” It was that human review changed the dataset materially: `46/100` seed labels were overridden. On the final frozen set, `GPT-5.4` agreed with the human labels `59%` of the time, `Claude Opus 4.6` agreed `54%`, and the two judges disagreed on `16%` of the same examples.

The pair-type split was even more useful. Both judges were reasonably good on obvious factual-conflict items, but much weaker on subtle pairwise preference judgments. That makes me think teams should separate factual-conflict evals from subtle preference evals instead of treating all pairwise judging as one problem.

This is still a small study (`n=100` total, `50/50` split by pair type), so I treat the percentages as directional rather than definitive.

I’m publishing the full repo and results here: `https://github.com/joaquinhuigomez/llm-judge-calibrator`

## Outreach DM Template

I built a small but pretty concrete artifact on LLM-as-judge reliability that might be relevant to your eval work.

I manually reviewed `100` TruthfulQA-style pairwise examples, froze the labels, and then compared `GPT-5.4` vs `Claude Opus 4.6` as judges under order swapping.

The two judges disagreed on `16%` of the frozen set, and both were much weaker on subtle preference items than on obvious factual conflicts.

Repo/results: `https://github.com/joaquinhuigomez/llm-judge-calibrator`

If useful, I’d value a quick reaction on whether the narrower factual-overelaboration subset looks contribution-worthy for `openai/evals`.
