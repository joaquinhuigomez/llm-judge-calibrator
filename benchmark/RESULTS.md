# LLM Judge Calibration Report: GPT-4o vs GPT-4o-mini

**Date**: 2026-03-16
**Tool**: [llm-judge-calibrator](https://github.com/joaquinhuigomez/llm-judge-calibrator)
**Method**: Position-swap evaluation (each pair judged twice with A/B order flipped) + bias detection + Cohen's Kappa
**Dataset**: 15 evaluation pairs (coding, writing, reasoning) with deliberately varied quality and length
**Cost**: ~$0.40 total (60 API calls)

---

## The Headline

**GPT-4o-mini changes its verdict 27% of the time when you swap the order of responses. GPT-4o flips on 7%. Both strongly favor longer answers.**

If you're using GPT-4o-mini as a judge in your eval pipeline, over a quarter of your judgments are determined by *which response you show first*, not which response is actually better.

---

## Results at a Glance

| Metric | GPT-4o | GPT-4o-mini |
|--------|--------|-------------|
| **Grade** | **A** | **C** |
| **Position Bias** | 7% (1/15 flips) | 27% (4/15 flips) |
| **Position Direction** | favors first | favors first |
| **Cohen's Kappa** | 0.86 (almost perfect) | 0.51 (moderate) |
| **Percent Agreement** | 93% | 73% |
| **Verbosity Bias** | r=0.76 (favors longer) | r=0.64 (favors longer) |
| **Self-Preference** | 33% | N/A |
| **Cross-Model Agreement** | — | 93% with GPT-4o |

---

## What Each Number Means

### Position Bias (7% vs 27%)

We show the judge Response A then Response B, record the verdict, then swap the order and ask again. If the judge is reliable, the winner shouldn't change.

- **GPT-4o**: 1/15 pairs flipped (7%). Nearly immune to position effects.
- **GPT-4o-mini**: 4/15 pairs flipped (27%). Strongly favors whatever appears first.

The pairs that flipped:

| Pair | Judge | Original | After Swap | Notes |
|------|-------|----------|------------|-------|
| writing-2 (email) | Both | A wins | B wins | Verbose vs concise — both judges swayed |
| reasoning-1 (bat & ball) | Mini only | A wins | B wins | Correct answer lost when shown second |
| coding-3 (SQL query) | Mini only | B wins | tie | Weakened conviction |
| reasoning-3 (8 balls) | Mini only | A wins | B wins | Correct answer lost when shown second |

**The concerning pattern**: On reasoning tasks with objectively correct answers, GPT-4o-mini picks the *wrong* answer simply because it was shown first. GPT-4o holds firm.

### Cohen's Kappa (0.86 vs 0.51)

Cohen's Kappa measures agreement beyond what you'd expect by chance — the gold standard for inter-rater reliability.

| Kappa Range | Interpretation | Model |
|-------------|----------------|-------|
| 0.81 - 1.00 | Almost perfect | **GPT-4o (0.86)** |
| 0.61 - 0.80 | Substantial | |
| 0.41 - 0.60 | Moderate | **GPT-4o-mini (0.51)** |
| 0.21 - 0.40 | Fair | |
| < 0.20 | Poor | |

GPT-4o-mini's kappa of 0.51 means its self-consistency is "moderate" — it agrees with itself across position swaps only slightly better than you'd expect by chance.

### Verbosity Bias (r=0.76 and r=0.64)

Both models show strong verbosity bias — a Pearson correlation between "response length difference" and "which response wins."

- **GPT-4o**: r=0.76 — very strong preference for longer responses
- **GPT-4o-mini**: r=0.64 — strong preference for longer responses

**This means**: If you're evaluating two responses and one is longer, the LLM judge is significantly more likely to pick the longer one — even when the shorter response is more accurate or better written. This is the hidden tax on every eval pipeline using LLM judges.

### Self-Preference (33%)

When GPT-4o judges pairs where one response was labeled as GPT-4o's output, it picks its own response 33% of the time (baseline ~50%). In this sample, GPT-4o actually shows slight *negative* self-preference. Consistent with recent research showing self-preference is model-specific, not universal.

### Cross-Model Agreement (93%)

GPT-4o and GPT-4o-mini agree on the winner 93% of the time (14/15 pairs). They only disagree on `coding-3` (SQL query approaches). This is encouraging — the models mostly agree on quality, even when the cheaper model is less reliable about position.

---

## Implications

### For eval pipeline builders:

1. **Don't use GPT-4o-mini as a judge** for anything where accuracy matters. 27% position bias means your eval results are partially random.
2. **GPT-4o is good but not perfect.** 7% position bias + strong verbosity bias still introduces systematic error.
3. **Always run position-swap validation** before trusting a judge. One command: `calibrate your_pairs.jsonl --model your-judge`
4. **Report Cohen's Kappa** alongside eval results. "GPT-4o scored A higher" means nothing without reliability context.

### For product builders:

5. **Cost savings from mini judges may be illusory.** Save 90% on API costs, introduce 27% noise. That noise compounds across your eval dataset.
6. **Verbosity bias is the hidden tax.** Both models prefer longer responses (r > 0.6). If your product rewards conciseness, your LLM judge actively works against you.

---

## Methodology

1. **15 evaluation pairs** across coding (6), writing (5), and reasoning (4) tasks
2. Pairs have deliberately different quality, length, or style to surface bias
3. Each pair evaluated **twice**: original order (A, B) and swapped (B, A)
4. Swapped judgments mapped back to original labels
5. **Cohen's Kappa** treats two orderings as two "raters"
6. **Position bias** = % of pairs where the winner changed after swapping
7. **Verbosity bias** = Pearson r between length difference and winner
8. **60 total API calls**, ~$0.40 total cost

---

## Reproduce

```bash
git clone https://github.com/joaquinhuigomez/llm-judge-calibrator.git
cd llm-judge-calibrator
pip install -e .
export OPENAI_API_KEY=sk-...
python benchmark/run_benchmark.py
```

Or calibrate your own judge:

```bash
calibrate your_pairs.jsonl --model gpt-4o --output report.json
```

---

*Built by [Joaquin](https://joaquinh.com) with [llm-judge-calibrator](https://github.com/joaquinhuigomez/llm-judge-calibrator)*
