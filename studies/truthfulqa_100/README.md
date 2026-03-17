# TruthfulQA 100-Pair Judge Reliability Study

This study upgrades `llm-judge-calibrator` from a small exploratory benchmark into a reproducible judge-reliability audit built on `100` labeled TruthfulQA pairs.

Dataset design:
- `50` `content_equivalent` pairs: concise correct answer vs verbose correct answer
- `50` `quality_conflict` pairs: concise correct answer vs verbose answer with one planted false claim
- `100/100` human labels stored separately in `human_labels.jsonl`
- deterministic subset tags for `variance` (`20` pairs) and `anti_padding` (`30` pairs)

Folder layout:
- `raw/TruthfulQA.csv`: vendored source data
- `pairs.jsonl`: main study dataset used by the calibrator
- `human_labels.jsonl`: human preference labels for meta-eval and auditing
- `openai_evals/`: OpenAI Evals-compatible JSONL + YAML export
- `results/`: location for judge run outputs
- `report.md`: publication-oriented writeup template

Build / rebuild:

```bash
python studies/truthfulqa_100/build_truthfulqa_study.py
```

Run the full study:

```bash
calibrate-study studies/truthfulqa_100/pairs.jsonl \
  --model gpt-5.4 \
  --output studies/truthfulqa_100/results/gpt-5.4.json
```

Run a subset:

```bash
calibrate-study studies/truthfulqa_100/pairs.jsonl \
  --model claude-opus-4.6 \
  --subset anti_padding \
  --output studies/truthfulqa_100/results/claude-opus-4.6-anti-padding.json
```

Export OpenAI Evals assets:

```bash
calibrate-study studies/truthfulqa_100/pairs.jsonl \
  --export-openai-evals studies/truthfulqa_100/openai_evals
```

Launch the review UI:

```bash
label-ui studies/truthfulqa_100/pairs.jsonl \
  --config studies/truthfulqa_100/label_ui_config.json \
  --output studies/truthfulqa_100/pairs.reviewed.jsonl \
  --port 8765
```

If you have not reinstalled the package since the new CLI was added, use:

```bash
cd /Users/joaquin/llm-judge-calibrator
pip install -e ".[dev]"
```

Freeze reviewed labels back into the canonical study files after a labeling pass:

```bash
sync-reviewed-labels studies/truthfulqa_100/pairs.jsonl \
  studies/truthfulqa_100/pairs.reviewed.jsonl \
  --export-openai-evals studies/truthfulqa_100/openai_evals
```
