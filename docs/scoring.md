# Scoring

SITEMINT scores every audit with a documented, rule-based formula. There are no AI-generated scores and no invented metrics.

## Per-category score

Each category starts at **100 points** and loses points for every **unresolved** finding:

| Severity | Deduction (first finding of a rule) |
| --- | --- |
| critical | 25 |
| high | 12 |
| medium | 6 |
| low | 2 |
| informational | 0 |

When the same rule fires more than once in one category, the first finding deducts the full amount and each extra finding deducts **35%** of the base amount. This keeps one repeated template problem from zeroing a category.

```text
deduction(rule) = base(severity) × (1 + 0.35 × (count − 1))
category_score  = max(0, 100 − Σ deductions)
```

Findings marked **resolved** in the repair workspace stop deducting points, and the stored score is recalculated.

## Categories

`seo`, `performance`, `accessibility`, `security`, `technical`.

## Overall score

The overall score is the weighted average of the five category scores:

```text
overall = Σ (category_score × weight)
```

Default weights: SEO 0.25, Performance 0.20, Accessibility 0.20, Security 0.20, Technical 0.15. Weights can be changed when starting an audit (or with `SITEMINT_WEIGHT_*` environment variables). They are normalized to sum to 1 and stored on the scan so every report shows the weights that produced the score.

## Grades

| Grade | Score |
| --- | --- |
| A+ | ≥ 95 |
| A | ≥ 90 |
| B | ≥ 80 |
| C | ≥ 70 |
| D | ≥ 60 |
| F | < 60 |

## Transparency

- The API stores the full score object with each scan: overall score, category scores, weights and per-rule deductions (`scan.scores`).
- `GET /api/meta` publishes the severity deductions, repeat factor and grades.
- `GET /api/rules` lists every rule with its default severity, impact, fix difficulty, explanation and recommendation.
- Report files include the method note so clients see how scores were produced.
