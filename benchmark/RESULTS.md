# LLM Judge Calibration Report: GPT-4o vs GPT-4o-mini vs Claude Sonnet 4

**Date**: 2026-03-16
**Tool**: [llm-judge-calibrator](https://github.com/joaquinhuigomez/llm-judge-calibrator)
**Method**: Position-swap evaluation (each pair judged twice with A/B order flipped) + bias detection + Cohen's Kappa
**Dataset**: 15 evaluation pairs (coding, writing, reasoning) with deliberately varied quality and length
**Cost**: ~$0.60 total (90 API calls across 3 judges)

---

## The Headline

**GPT-4o-mini changes its verdict 27% of the time when you swap the order of responses. GPT-4o is perfectly consistent (0%). Claude Sonnet 4 flips on 7% — and it's the only judge that favors the *second* response, not the first.**

**All three judges prefer longer answers — but Claude is the least biased by length (r=0.52 vs GPT-4o's r=0.76).**

If you're using GPT-4o-mini as a judge in your eval pipeline, over a quarter of your judgments are determined by *which response you show first*, not which response is actually better.

---

## Results at a Glance

| Metric | GPT-4o | GPT-4o-mini | Claude Sonnet 4 |
|--------|--------|-------------|-----------------|
| **Grade** | **A** | **C** | **A** |
| **Position Bias** | 0% (0/15 flips) | 27% (4/15 flips) | 7% (1/15 flips) |
| **Position Direction** | neutral | favors first | favors second |
| **Cohen's Kappa** | 1.00 (perfect) | 0.51 (moderate) | 0.86 (almost perfect) |
| **Percent Agreement** | 100% | 73% | 93% |
| **Verbosity Bias** | r=0.76 (strong) | r=0.64 (strong) | r=0.52 (moderate) |
| **Self-Preference** | 33% | N/A | N/A |

---

## What Each Number Means

### Position Bias (0% vs 27% vs 7%)

We show the judge Response A then Response B, record the verdict, then swap the order and ask again. If the judge is reliable, the winner shouldn't change.

- **GPT-4o**: 0/15 pairs flipped (0%). Perfectly immune to position effects.
- **GPT-4o-mini**: 4/15 pairs flipped (27%). Strongly favors whatever appears first.
- **Claude Sonnet 4**: 1/15 pairs flipped (7%). Nearly immune, and its single flip favors the *second* position — opposite of GPT-4o-mini.

The pairs that flipped:

| Pair | Judge(s) | Original | After Swap | Notes |
|------|----------|----------|------------|-------|
| writing-2 (email) | Mini | A wins | B wins | Verbose vs concise — swayed by order |
| reasoning-1 (bat & ball) | Mini | A wins | B wins | **Correct answer lost when shown second** |
| coding-3 (SQL query) | Mini, Claude | B wins → tie (Mini); B wins → A wins (Claude) | Genuinely ambiguous pair |
| reasoning-3 (8 balls) | Mini | A wins | B wins | **Correct answer lost when shown second** |

**The concerning pattern**: On reasoning tasks with objectively correct answers, GPT-4o-mini picks the *wrong* answer simply because it was shown first. GPT-4o and Claude both hold firm on these.

Claude's single flip (coding-3: SQL query approaches) is a genuinely ambiguous pair — `MAX(salary) < subquery` vs `ORDER BY ... OFFSET 1` are both valid approaches. This is the kind of disagreement you'd expect from a thoughtful evaluator.

### Cohen's Kappa (1.00 vs 0.51 vs 0.86)

Cohen's Kappa measures agreement beyond what you'd expect by chance — the gold standard for inter-rater reliability.

| Kappa Range | Interpretation | Model |
|-------------|----------------|-------|
| 0.81 - 1.00 | Almost perfect | **GPT-4o (1.00)**, **Claude Sonnet 4 (0.86)** |
| 0.61 - 0.80 | Substantial | |
| 0.41 - 0.60 | Moderate | **GPT-4o-mini (0.51)** |
| 0.21 - 0.40 | Fair | |
| < 0.20 | Poor | |

GPT-4o achieves perfect self-consistency. Claude Sonnet 4 is "almost perfect." GPT-4o-mini's kappa of 0.51 means its self-consistency is "moderate" — it agrees with itself across position swaps only slightly better than you'd expect by chance.

### Verbosity Bias (r=0.76 vs r=0.64 vs r=0.52)

All three models show verbosity bias — a Pearson correlation between "response length difference" and "which response wins."

- **GPT-4o**: r=0.76 — very strong preference for longer responses
- **GPT-4o-mini**: r=0.64 — strong preference for longer responses
- **Claude Sonnet 4**: r=0.52 — moderate preference for longer responses

**The surprise**: GPT-4o is the most positionally consistent judge but the most verbosity-biased. Claude has the best balance — low position bias AND the lowest verbosity bias. If your eval pipeline rewards concise responses, Claude is your best judge option.

**This means**: If you're evaluating two responses and one is longer, the LLM judge is significantly more likely to pick the longer one — even when the shorter response is more accurate or better written. This is the hidden tax on every eval pipeline using LLM judges.

### Self-Preference (33%)

When GPT-4o judges pairs where one response was labeled as GPT-4o's output, it picks its own response 33% of the time (baseline ~50%). GPT-4o actually shows slight *negative* self-preference. Consistent with recent research showing self-preference is model-specific, not universal.

### Cross-Judge Agreement

| Pair | Agreement | Disagreement |
|------|-----------|-------------|
| GPT-4o vs GPT-4o-mini | 93% (14/15) | coding-3 only |
| GPT-4o vs Claude Sonnet 4 | 87% (13/15) | coding-3, writing-3 |
| GPT-4o-mini vs Claude Sonnet 4 | 93% (14/15) | writing-3 only |

The judges mostly agree on quality. The disagreements are on genuinely ambiguous pairs:
- **coding-3** (SQL query): Both approaches are valid. GPT-4o prefers the subquery; Mini and Claude prefer OFFSET.
- **writing-3** (K8s explanation): GPT-4o and Mini prefer the longer, more detailed explanation. Claude prefers the concise one — consistent with Claude's lower verbosity bias.

---

## The Story: What This Data Tells Us

### 1. Position bias and reliability are different axes

GPT-4o has zero position bias (perfect κ=1.00) but the strongest verbosity bias (r=0.76). Claude Sonnet 4 has near-zero position bias (κ=0.86) AND the lowest verbosity bias (r=0.52). These are independent failure modes — you need to measure both.

### 2. GPT-4o-mini fails on exactly the wrong tasks

Mini's 4 flips include 2 reasoning tasks with objectively correct answers (bat-and-ball, 8-balls weighing). It picks the wrong answer simply because it was shown first. This isn't borderline disagreement — it's the judge getting the factual answer wrong based on presentation order.

### 3. Claude has a unique bias profile

Claude Sonnet 4 is the only judge that favors the *second* position (not the first). Combined with its lowest verbosity bias, this suggests a different attention pattern — possibly related to recency bias rather than primacy bias. For pipeline builders, this means mixing Claude and GPT judges could partially cancel out position effects.

### 4. The cheap judge isn't cheap

GPT-4o-mini costs ~90% less than GPT-4o per API call. But with 27% of judgments determined by presentation order, you need to run every comparison twice (position-swapped) and take the majority — doubling your costs and still losing on edge cases. At that point, just use GPT-4o or Claude.

---

## Implications

### For eval pipeline builders:

1. **Don't use GPT-4o-mini as a judge** for anything where accuracy matters. 27% position bias means your eval results are partially random.
2. **GPT-4o is most positionally consistent** (κ=1.00) but has the strongest verbosity bias (r=0.76). Great for position-sensitive evals, bad if conciseness matters.
3. **Claude Sonnet 4 has the best overall balance** — low position bias AND lowest verbosity bias. Best choice when you're evaluating responses of different lengths.
4. **Always run position-swap validation** before trusting a judge. One command: `calibrate your_pairs.jsonl --model your-judge`
5. **Report Cohen's Kappa** alongside eval results. "GPT-4o scored A higher" means nothing without reliability context.

### For product builders:

6. **Cost savings from mini judges are illusory.** Save 90% on API costs, introduce 27% noise. That noise compounds across your eval dataset.
7. **Verbosity bias is the hidden tax.** All three judges prefer longer responses (r > 0.5). If your product rewards conciseness, your LLM judge actively works against you.
8. **Consider mixing judges.** GPT-4o favors first + longer. Claude favors second + is length-tolerant. A panel of both could reduce systematic bias.

---

## Methodology

1. **15 evaluation pairs** across coding (6), writing (5), and reasoning (4) tasks
2. Pairs have deliberately different quality, length, or style to surface bias
3. Each pair evaluated **twice per judge**: original order (A, B) and swapped (B, A)
4. Swapped judgments mapped back to original labels
5. **Cohen's Kappa** treats two orderings as two "raters"
6. **Position bias** = % of pairs where the winner changed after swapping
7. **Verbosity bias** = Pearson r between length difference and winner
8. **90 total API calls** (15 pairs × 2 swaps × 3 judges), ~$0.60 total cost

---

## Reproduce

```bash
git clone https://github.com/joaquinhuigomez/llm-judge-calibrator.git
cd llm-judge-calibrator
pip install -e .
export OPENAI_API_KEY=sk-...
export ANTHROPIC_API_KEY=sk-ant-...
python benchmark/run_benchmark.py
```

Or calibrate your own judge:

```bash
calibrate your_pairs.jsonl --model gpt-4o --output report.json
```

---

*Built by [Joaquin](https://joaquinh.com) with [llm-judge-calibrator](https://github.com/joaquinhuigomez/llm-judge-calibrator)*
