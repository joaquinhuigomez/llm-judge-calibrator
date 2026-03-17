# Social Launch Pack

## X Post Option 1

I built a `100`-pair human-reviewed LLM-as-judge audit on TruthfulQA-style factual questions.

Human review overrode `46%` of the seed labels.

On the frozen set:
- `GPT-5.4`: `59%` human agreement
- `Claude Opus 4.6`: `54%`
- judge-vs-judge disagreement: `16%`

Repo: `<repo-link>`

## X Post Option 2

New result: frontier LLM judges are decent on obvious factual conflicts and much weaker on subtle pairwise preferences.

I reviewed `100/100` examples by hand.

`GPT-5.4` agreed with the final human labels `59%` of the time.
`Claude Opus 4.6`: `54%`.

Full study: `<repo-link>`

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
  - `quality_conflict`: `74%`
  - `content_equivalent`: `44%`
- `Claude Opus 4.6`
  - `quality_conflict`: `76%`
  - `content_equivalent`: `32%`

### Post 4

This changed how I think about judge pipelines.

If you use one LLM judge for subtle pairwise comparisons, you can get false confidence from:

- weak gold data
- order sensitivity
- hidden preferences around brevity vs elaboration

### Post 5

I’m publishing the full repo, frozen labels, and comparison outputs here:

`<repo-link>`

I also extracted a narrower follow-up eval candidate around factual overelaboration for a possible `openai/evals` contribution.

## LinkedIn Version

I built a `100`-pair human-reviewed judge-reliability study to test a simple question: how reliable are frontier LLMs when used as pairwise judges?

I started with a generated TruthfulQA-style dataset, manually reviewed all `100` examples, and then ran both `GPT-5.4` and `Claude Opus 4.6` with order-swapped pairwise judging.

The most important result was not which model “won.” It was that human review changed the dataset materially: `46/100` seed labels were overridden. On the final frozen set, `GPT-5.4` agreed with the human labels `59%` of the time, `Claude Opus 4.6` agreed `54%`, and the two judges disagreed on `16%` of the same examples.

The pair-type split was even more useful. Both judges were reasonably good on obvious factual-conflict items, but much weaker on subtle pairwise preference judgments. That makes me think teams should separate factual-conflict evals from subtle preference evals instead of treating all pairwise judging as one problem.

I’m publishing the full repo and results here: `<repo-link>`

## Outreach DM Template

I built a small but pretty concrete artifact on LLM-as-judge reliability that might be relevant to your eval work.

I manually reviewed `100` TruthfulQA-style pairwise examples, froze the labels, and then compared `GPT-5.4` vs `Claude Opus 4.6` as judges under order swapping.

The two judges disagreed on `16%` of the frozen set, and both were much weaker on subtle preference items than on obvious factual conflicts.

Repo/results: `<repo-link>`

If useful, I’d value a quick reaction on whether the narrower factual-overelaboration subset looks contribution-worthy for `openai/evals`.
