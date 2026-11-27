# Variance Engine: Explainable, Controlled AI-Assisted Variance Commentary

A small, end-to-end pipeline that turns budget-versus-actual data into reviewed CFO commentary. It is built to show how AI can be used in month-end reporting **with controls**, not blindly.

All data is **synthetic** (fictional company "Atlas Fluid Systems", FY2026, actuals through October, 10 periods). No employer data is used.

## What it does

1. **SQL layer** (`sql/`): SQLite schema and parameterized queries for sales (units, price, unit cost by product, region, scenario) and opex (by category, with a forecast scenario).
2. **Variance math** (`src/variance.py`):
   - Gross profit bridge: budget, volume, mix, price, unit cost, actual. Reconciles to zero (tested).
   - Segment drivers (product by region) with materiality thresholds and how many consecutive months each effect has persisted.
   - Opex classification into **timing** (the forecast shows an offsetting reversal), **run-rate** (material for 3 or more consecutive months), or **one-time** (prior months near budget, no reversal).
3. **Commentary** (`src/commentary.py`):
   - Facts are structured and every number is pre-formatted.
   - An optional LLM (Claude Messages API, standard library only) writes two sentences per driver from those facts. A deterministic template is used when no key is set.
   - **Grounding gate:** every number in the text must appear verbatim in the facts. Failing text is retried once, then replaced by the template and flagged. LLM text that fails is never shown.
4. **Human review** (`src/review.py`, `outputs/review_queue.csv`): every item starts as `pending`. Only items marked `approve` or `edit` are published by `finalize()`.
5. **Report** (`src/report.py`): self-contained HTML with month and YTD waterfalls, the review queue, and evaluation results.
6. **Evaluation** (`src/evaluate.py`): scores detection and classification against effects injected by the data generator, and tests the grounding gate with deliberately bad model outputs.

## Run it

```
pip install -r requirements.txt
python run_demo.py            # deterministic template commentary
python run_demo.py --llm      # needs ANTHROPIC_API_KEY (optional ANTHROPIC_MODEL)
python -m pytest tests -q
```

Open `outputs/variance_report.html`.

## Results on the synthetic dataset (October 2026)

| Check | Result |
|---|---|
| Injected drivers detected | 8 of 8 (4 gross profit, 4 opex) |
| False positives | 0 |
| Opex classification (timing, run-rate, one-time) | 4 of 4 correct |
| Direction (favorable or unfavorable) | 8 of 8 correct |
| Bridge reconciliation (month and YTD) | exactly zero |
| Grounding gate: invented number, API error | both fall back to template; faithful copy passes |
| Unit tests | 7 passing |

Month gross profit bridge: budget $4.67M, volume plus $14K, mix plus $4K, price minus $74K, unit cost minus $81K, actual $4.53M.

## Honest limits (read these)

- **The LLM path has not been run end to end.** The demo and all results above use the deterministic template because no API key was available when this was built. The LLM function, prompt, retry, and fallback logic are implemented and the fallback is unit-tested with fake model outputs, but real model behavior against the gate is untested. Run `--llm` and inspect `source` and `issues` in the report.
- **The evaluation is circular.** The ground truth was injected by this repo's generator, so 100 percent recall shows the logic works as designed. It is a regression test, not evidence of accuracy on a real ledger with messy mappings, reclasses, and accruals.
- **Grounding checks numbers, not truth.** The gate stops invented or mis-copied figures. It cannot confirm a cause. Commentary therefore never states a cause and always routes it to the business owner.
- **Thresholds are judgmental** (`variance.py`, top of file) and would need tuning per company.
- **Mix** is computed at product-by-region grain with budget unit margins. Other mix definitions (revenue-based, product-only) give different splits.
- The timing rule relies on a forecast that shows the reversal. Without a forecast, a timing item would be classified as one-time.

## Extending it

Replace `generate_data.py` with a loader for ledger exports, add a cause-evidence table (for example, deal notes or supplier price files) as extra structured facts, add a Streamlit front end for the review step, and log reviewer edits to measure how often drafts need changes.
