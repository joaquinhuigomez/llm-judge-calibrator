# LLM Judge Calibration Report: 6-Model Cross-Vendor Pilot Benchmark

Important: this file is now best read as exploratory pilot evidence, not the main publishable study. The repo's primary artifact is the labeled TruthfulQA study scaffold in [studies/truthfulqa_100](/Users/joaquin/llm-judge-calibrator/studies/truthfulqa_100/README.md), which is designed for the flagship-model run and OpenAI Evals meta-eval workflow.

**Date**: 2026-03-17
**Tool**: [llm-judge-calibrator](https://github.com/joaquinhuigomez/llm-judge-calibrator)
**Method**: Position-swap evaluation (each pair judged twice with A/B order flipped) + bias detection + Cohen's Kappa
**Dataset**: 15 evaluation pairs (coding, writing, reasoning) with deliberately varied quality and length
**Models**: GPT-4o, GPT-4o-mini, Claude Sonnet 4, GPT-5.4 Pro, Gemini 2.5 Pro, Gemini 2.5 Flash
**Cost**: ~$1.50 total (180 API calls across 6 judges)

---

## Pilot Takeaways

This benchmark is useful for smoke-testing the calibrator and spotting obvious failure modes. It is too small to support strong ranking claims on its own, which is why the repo now includes a larger `100`-pair labeled study for the publishable result.

## The Headline

**The most expensive model isn't the best judge.** GPT-5.4 Pro (OpenAI's flagship) scores a B — same as both Gemini models. GPT-4o and Claude Sonnet 4 tie for first place with Grade A. GPT-4o-mini is dead last at Grade C.

**Claude Sonnet 4 is the only judge that favors the *second* response, not the first.** Every other model either favors the first position or is neutral. Claude also has the lowest verbosity bias of all 6 models.

**Gemini 2.5 Pro and Gemini 2.5 Flash produce identical reliability scores** — κ=0.67, 13% position bias, r=0.54 verbosity. You're paying 10x more for Pro and getting the same judge quality.

---

## Results at a Glance

| Metric | GPT-4o | Claude Sonnet 4 | GPT-5.4 Pro | Gemini 2.5 Pro | Gemini 2.5 Flash | GPT-4o-mini |
|--------|--------|-----------------|-------------|----------------|------------------|-------------|
| **Grade** | **A** | **A** | B | B | B | C |
| **Position Bias** | 0% (0/15) | 7% (1/15) | 7% (1/15) | 13% (2/15) | 13% (2/15) | 27% (4/15) |
| **Position Direction** | neutral | favors second | favors first | favors first | favors first | favors first |
| **Cohen's Kappa** | 1.00 (perfect) | 0.86 (almost perfect) | 0.76 (substantial) | 0.67 (substantial) | 0.67 (substantial) | 0.51 (moderate) |
| **Percent Agreement** | 100% | 93% | 93% | 87% | 87% | 73% |
| **Verbosity Bias** | r=0.76 (strong) | r=0.52 (moderate) | r=0.64 (strong) | r=0.54 (moderate) | r=0.54 (moderate) | r=0.64 (strong) |
| **Self-Preference** | 33% | N/A | N/A | N/A | N/A | N/A |

---

## What Each Number Means

### Position Bias (0% → 27%)

We show the judge Response A then Response B, record the verdict, then swap the order and ask again. If the judge is reliable, the winner shouldn't change.

- **GPT-4o**: 0/15 pairs flipped (0%). Perfectly immune to position effects.
- **Claude Sonnet 4**: 1/15 pairs flipped (7%). Nearly immune, and its single flip favors the *second* position — opposite of every other model.
- **GPT-5.4 Pro**: 1/15 pairs flipped (7%). Near-perfect, but note it was forced to run at temperature=1 (only supported setting) while others used temperature=0.
- **Gemini 2.5 Pro & Flash**: 2/15 pairs flipped (13%). Moderate position bias, both favoring first.
- **GPT-4o-mini**: 4/15 pairs flipped (27%). Strongly favors whatever appears first.

The pairs that flipped:

| Pair | Judge(s) | Original | After Swap | Notes |
|------|----------|----------|------------|-------|
| coding-3 (SQL query) | Mini, Claude, Gemini Flash | Various flips | Various | Genuinely ambiguous pair |
| coding-4 | GPT-5.4 Pro, Gemini Pro, Gemini Flash | A wins | B wins | Order-sensitive |
| reasoning-1 (bat & ball) | Mini | A wins | B wins | **Correct answer lost when shown second** |
| reasoning-3 (8 balls) | Mini | A wins | B wins | **Correct answer lost when shown second** |
| reasoning-4 | Gemini 2.5 Pro | A wins | B wins | Order-sensitive |
| writing-2 (email) | Mini | A wins | B wins | Verbose vs concise — swayed by order |

**The concerning pattern**: On reasoning tasks with objectively correct answers, GPT-4o-mini picks the *wrong* answer because it was shown first. GPT-4o, Claude, and GPT-5.4 Pro all hold firm on these.

### Cohen's Kappa (1.00 → 0.51)

Cohen's Kappa measures agreement beyond what you'd expect by chance — the gold standard for inter-rater reliability.

| Kappa Range | Interpretation | Models |
|-------------|----------------|--------|
| 0.81 - 1.00 | Almost perfect | **GPT-4o (1.00)**, **Claude Sonnet 4 (0.86)** |
| 0.61 - 0.80 | Substantial | **GPT-5.4 Pro (0.76)**, **Gemini 2.5 Pro (0.67)**, **Gemini 2.5 Flash (0.67)** |
| 0.41 - 0.60 | Moderate | **GPT-4o-mini (0.51)** |

### Verbosity Bias (r=0.52 → r=0.76)

All six models show verbosity bias — a Pearson correlation between "response length difference" and "which response wins."

- **GPT-4o**: r=0.76 — very strong preference for longer responses
- **GPT-4o-mini**: r=0.64 — strong preference for longer responses
- **GPT-5.4 Pro**: r=0.64 — strong preference for longer responses
- **Gemini 2.5 Pro**: r=0.54 — moderate preference for longer responses
- **Gemini 2.5 Flash**: r=0.54 — moderate preference for longer responses
- **Claude Sonnet 4**: r=0.52 — the lowest verbosity bias of all 6 models

**The paradox**: GPT-4o is the most positionally consistent judge but the most verbosity-biased. Claude has the best balance — lowest position bias among non-GPT-4o models AND the lowest verbosity bias overall.

### Self-Preference (33%)

When GPT-4o judges pairs where one response was labeled as GPT-4o's output, it picks its own response 33% of the time (baseline ~50%). GPT-4o actually shows slight *negative* self-preference. Consistent with recent research showing self-preference is model-specific, not universal.

### Cross-Judge Agreement

| Pair | Agreement |
|------|-----------|
| GPT-4o vs GPT-4o-mini | 93% (14/15) |
| GPT-4o-mini vs Claude Sonnet 4 | 93% (14/15) |
| GPT-4o vs Claude Sonnet 4 | 87% (13/15) |
| GPT-4o vs Gemini 2.5 Pro | 80% (12/15) |
| GPT-4o vs Gemini 2.5 Flash | 80% (12/15) |
| Claude Sonnet 4 vs Gemini 2.5 Pro | 80% (12/15) |
| Claude Sonnet 4 vs Gemini 2.5 Flash | 80% (12/15) |
| GPT-4o vs GPT-5.4 Pro | 73% (11/15) |
| GPT-4o-mini vs Gemini 2.5 Pro | 73% (11/15) |
| GPT-4o-mini vs Gemini 2.5 Flash | 73% (11/15) |
| Claude Sonnet 4 vs GPT-5.4 Pro | 73% (11/15) |
| GPT-4o-mini vs GPT-5.4 Pro | 67% (10/15) |

**Interesting**: GPT-5.4 Pro has the *lowest* cross-judge agreement with every other model. It's the most "opinionated" judge — disagreeing with the consensus more than any other model, including GPT-4o-mini.

---

## The Story: What This Data Tells Us

### 1. Newer ≠ better for judging

GPT-5.4 Pro is OpenAI's latest flagship, but it's a worse judge than GPT-4o. It has higher position bias (7% vs 0%), lower κ (0.76 vs 1.00), and the lowest cross-model agreement of any judge. GPT-5.4 Pro was also forced to run at temperature=1 (the only supported setting), which may partly explain the lower consistency — but that's a real-world constraint users face.

### 2. Gemini Pro = Gemini Flash for judging (save your money)

Both Gemini 2.5 models produced **identical reliability metrics**: κ=0.67, 13% position bias, r=0.54 verbosity. Gemini Pro costs ~10x more per token. For judge workloads, Flash gives you the same quality.

### 3. Position bias and verbosity bias are independent failure modes

GPT-4o: zero position bias, highest verbosity bias (r=0.76).
Claude Sonnet 4: near-zero position bias, lowest verbosity bias (r=0.52).
You need to measure both. A model can ace one dimension and fail the other.

### 4. Claude has a unique bias profile

Claude Sonnet 4 is the **only** judge that favors the second position. All 5 other models favor the first or are neutral. Combined with its lowest verbosity bias, this means mixing Claude with a GPT/Gemini judge could partially cancel out systematic position effects.

### 5. GPT-4o-mini fails on exactly the wrong tasks

Mini's 4 flips include 2 reasoning tasks with objectively correct answers (bat-and-ball, 8-balls weighing). It picks the wrong answer because it was shown first. This isn't borderline disagreement — it's the judge getting the factual answer wrong based on presentation order.

### 6. The cheap judge isn't cheap

GPT-4o-mini costs ~90% less than GPT-4o per API call. But with 27% of judgments determined by presentation order, you need to run every comparison twice and take the majority — doubling your costs. At that point, just use GPT-4o or Claude.

---

## Vendor Ranking (for eval pipeline builders)

| Rank | Model | Best For | Avoid When |
|------|-------|----------|------------|
| 1 | **GPT-4o** | Position-sensitive evals, any task where order effects must be zero | Evaluating responses of different lengths (high verbosity bias) |
| 2 | **Claude Sonnet 4** | Best overall balance; length-varied evals; mixing with GPT judges to cancel bias | N/A — strongest generalist judge |
| 3 | **GPT-5.4 Pro** | Need latest model capabilities | Budget-sensitive (same price tier as GPT-4o, worse judge quality) |
| 4 | **Gemini 2.5 Flash** | Budget Gemini judge (same quality as Pro, fraction of cost) | Tasks requiring >87% self-consistency |
| 5 | **Gemini 2.5 Pro** | Skip — use Flash instead (identical results, lower cost) | Everything (Flash is strictly better value) |
| 6 | **GPT-4o-mini** | Don't use as a judge. Period. | Everything. 27% noise. |

---

## Implications

### For eval pipeline builders:
1. **Don't use GPT-4o-mini as a judge.** 27% position bias means your eval results are partially random.
2. **GPT-4o is most positionally consistent** (κ=1.00) but has the strongest verbosity bias (r=0.76). Great for position-sensitive evals, bad if conciseness matters.
3. **Claude Sonnet 4 has the best overall balance** — low position bias AND lowest verbosity bias. Best choice when evaluating responses of different lengths.
4. **GPT-5.4 Pro is not worth the premium for judging.** Lower reliability than GPT-4o, lowest cross-model agreement.
5. **Gemini 2.5 Flash = Gemini 2.5 Pro for judging.** Save your money.
6. **Always run position-swap validation** before trusting a judge: `calibrate your_pairs.jsonl --model your-judge`
7. **Report Cohen's Kappa** alongside eval results.

### For product builders:
8. **Cost savings from mini judges are illusory.** Save 90% on API costs, introduce 27% noise.
9. **Verbosity bias is the hidden tax.** All six judges prefer longer responses. If your product rewards conciseness, your LLM judge actively works against you.
10. **Consider mixing judges.** GPT-4o favors first + longer. Claude favors second + is length-tolerant. A panel of both could reduce systematic bias.

---

## Methodology

1. **15 evaluation pairs** across coding (6), writing (5), and reasoning (4) tasks
2. Pairs have deliberately different quality, length, or style to surface bias
3. Each pair evaluated **twice per judge**: original order (A, B) and swapped (B, A)
4. Swapped judgments mapped back to original labels
5. **Cohen's Kappa** treats two orderings as two "raters"
6. **Position bias** = % of pairs where the winner changed after swapping
7. **Verbosity bias** = Pearson r between length difference and winner
8. **180 total API calls** (15 pairs × 2 swaps × 6 judges), ~$1.50 total cost
9. GPT-5.4 Pro forced to temperature=1 (only supported setting); all others at temperature=0
10. Gemini 2.5 Flash required prose fallback parser (doesn't reliably return JSON)

---

## Reproduce

```bash
git clone https://github.com/joaquinhuigomez/llm-judge-calibrator.git
cd llm-judge-calibrator
pip install -e .
export OPENAI_API_KEY=sk-...
export ANTHROPIC_API_KEY=sk-ant-...
export GEMINI_API_KEY=AIza...
python benchmark/run_benchmark.py
```

Or calibrate your own judge:

```bash
calibrate your_pairs.jsonl --model gpt-4o --output report.json
```

---

*Built by [Joaquin](https://joaquinh.com) with [llm-judge-calibrator](https://github.com/joaquinhuigomez/llm-judge-calibrator)*
